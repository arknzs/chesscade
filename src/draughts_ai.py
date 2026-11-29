from copy import copy
from time import monotonic

def king_move(game):
    """Alpha-beta negamax as in easyAI (zulko.github.io/easyAI), with full capture chains."""
    end=monotonic()+1.2
    def search(g,depth,alpha,beta):
        if monotonic()>end:raise TimeoutError
        if g.result:return (0 if g.result.startswith("Ничья") else -10000-depth),None
        if not depth:
            value=0
            for (x,y),piece in g.board.items():
                side=1 if piece>0 else -1
                value+=side*((330 if abs(piece)==2 else 100+4*(7-y if side==1 else y))+7-abs(3.5-x)-abs(3.5-y))
            return value*g.turn,None
        best=-float("inf")
        choice=None
        for src,options in g.legal().items():
            for dst in options:
                child=copy(g)
                child.board=g.board.copy()
                child.seen=g.seen.copy()
                child.captured=g.captured.copy()
                child.move(src,dst)
                if child.turn==g.turn:score=search(child,depth,alpha,beta)[0]
                else:score=-search(child,depth-1,-beta,-alpha)[0]
                if score>best:best,choice=score,(src,dst)
                alpha=max(alpha,best)
                if alpha>=beta:return best,choice
        return best,choice
    best=next((s,d) for s,m in game.legal().items() for d in m)
    for depth in range(1,7):
        try:best=search(game,depth,-float("inf"),float("inf"))[1]
        except TimeoutError:break
    return best
