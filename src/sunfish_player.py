"""Adapter for Thomas Ahle's Sunfish, bundled under GPL-3.0."""
import time

import chess
from engine import sunfish

SUNFISH_DEPTHS = {"Новичок": 1, "Клубный": 2, "Эксперт": 3, "Мастер": 4}


def position(board):
    cells = list(sunfish.initial)
    score = 0
    for square in chess.SQUARES:
        index = sunfish.parse(chess.square_name(square))
        piece = board.piece_at(square)
        cells[index] = piece.symbol() if piece else "."
        if piece:
            table = sunfish.pst[piece.symbol().upper()]
            score += table[index] if piece.color else -table[119-index]
    rights = (board.has_queenside_castling_rights, board.has_kingside_castling_rights)
    state = sunfish.Position("".join(cells), score, tuple(f(True) for f in rights),
                             tuple(f(False) for f in reversed(rights)),
                             sunfish.parse(chess.square_name(board.ep_square)) if board.ep_square is not None else 0, 0)
    return state if board.turn else state.rotate()


def sunfish_move(board, depth):
    root = board.root()
    state = position(root)
    history = [state]
    for move in board.move_stack:
        i, j = (sunfish.parse(chess.square_name(sq)) for sq in (move.from_square, move.to_square))
        if not root.turn:
            i, j = 119-i, 119-j
        prom = chess.piece_symbol(move.promotion).upper() if move.promotion else ""
        state = state.move(sunfish.Move(i, j, prom))
        history.append(state)
        root.push(move)
    searcher = sunfish.Searcher()
    searcher.deadline = time.time() + (0.25, 0.6, 1.2, 2.5)[depth-1]
    best = next(iter(board.legal_moves))
    try:
        for _, gamma, score, move in searcher.search(history, depth):
            if move and score >= gamma:
                i, j = (move.i, move.j) if board.turn else (119-move.i, 119-move.j)
                candidate = chess.Move.from_uci(sunfish.render(i)+sunfish.render(j)+move.prom.lower())
                if candidate in board.legal_moves:
                    best = candidate
    except sunfish.Stop:
        pass
    return best.uci()
