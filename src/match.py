import random
import time
import chess


MAX_ENERGY = 5


class Match:
    def __init__(self, interval, qte, external, *, bot_loss_limit=None, undertale=True):
        self.board = chess.Board()
        self.interval = interval
        self.qte = qte
        self.external = external and undertale
        self.undertale=undertale
        self.bot_loss_limit = bot_loss_limit
        self.charges=[3,3]
        self.ready=[0.,0.]
        self.hp = [MAX_ENERGY, MAX_ENERGY]
        self.event = None
        self.serial = 0
        self.history = []
        self.capture_wins=[{},{}]
        self.result = ""
        self.primal_rewinds=set()
        self.recovery_queue=[]
        self.failed_recovery=[]
        self.notice = ""

    def challenge(self, kind, move=""):
        self.serial += 1
        self.event = dict(kind=kind, move=move, id=self.serial, seed=random.randrange(1000000))

    def throw(self, sender):
        now=time.monotonic()
        if self.result or self.event or sender==self.board.turn or not self.charges[sender] or now<self.ready[sender]:
            return False
        self.charges[sender]-=1
        self.ready[sender]=now+60
        self.challenge("duel")
        return True

    def action(self, sender, kind):
        if self.result or self.event or kind not in ("undo","draw","resign","energy"):
            return False
        if kind=="resign":
            self.result="Сдались " + ("белые · победа чёрных" if sender else "чёрные · победа белых")
            return True
        count=2 if self.board.turn==sender else 1
        if kind=="undo" and len(self.history)<count:
            return False
        self.challenge("offer")
        self.event.update(action=kind,sender=sender,count=count)
        return True

    def reply(self, sender, ident, accepted):
        offer=self.event
        if not offer or offer["kind"]!="offer" or offer["id"]!=ident or offer["sender"]==sender:
            return False
        self.event=None
        if accepted and offer["action"]=="draw":
            self.result="Ничья по соглашению"
        elif accepted and offer["action"]=="energy":
            self.challenge("survival")
        elif accepted:
            for _ in range(offer["count"]):
                self.board.pop()
                self.history.pop()
        return True

    def lose_hearts(self,sides):
        for side in sides:
            self.hp[side]=max(0,self.hp[side]-1)
        if self.bot_loss_limit is not None and self.hp[1]>self.bot_loss_limit:
            self.hp[0]=max(1,self.hp[0])
        if 0 in self.hp:
            self.recovery_queue=[s for s in (1,0) if not self.hp[s]]
            self.failed_recovery=[]
            self.next_recovery()

    def next_recovery(self):
        self.event=None
        while self.recovery_queue:
            side=self.recovery_queue.pop(0)
            if side==0 and self.bot_loss_limit is not None:
                self.failed_recovery.append(side)
                continue
            self.challenge("surrender_prompt")
            self.event["side"]=side
            return
        if self.failed_recovery:
            self.result=("Ничья по сердцам" if len(self.failed_recovery)==2 else
                         "Победа "+("чёрных" if self.failed_recovery[0] else "белых")+" по сердцам")

    def recovery(self,side,ident,ok):
        e=self.event
        if not e or e["id"]!=ident or e.get("side")!=side:return False
        if e["kind"]=="surrender_prompt":
            if ok:
                self.challenge("queen_laugh")
                self.event["side"]=side
            else:
                self.challenge("recovery")
                self.event.update(side=side,trials=random.sample(range(8),3),index=0)
        elif e["kind"]=="recovery" and ok and e["index"]<2:
            self.challenge("recovery")
            self.event.update(side=side,trials=e["trials"],index=e["index"]+1)
        elif e["kind"] in ("queen_laugh","recovery"):
            if e["kind"]=="recovery" and ok:
                self.hp[side]=random.randint(1,3)
                self.notice=f"Возвращение в партию · сердца: {self.hp[side]}"
            else:self.failed_recovery.append(side)
            self.next_recovery()
        else:return False
        return True

    def end_survival(self,dead):
        if not self.event or self.event["kind"] not in ("survival","duel","arena"): return
        if self.event["kind"]=="survival" and not dead:
            return
        event,self.event=self.event,None
        if event["kind"]!="survival":
            if event["kind"]=="arena":
                reward=2 if event.get("pattern") in (6,7) else 1
                for side in (0,1):
                    if side not in dead:self.hp[side]=min(MAX_ENERGY,self.hp[side]+reward)
            self.lose_hearts(dead)
            if not self.result and event["move"] and self.board.turn not in dead:
                self.commit(chess.Move.from_uci(event["move"]))
            return
        if len(dead)==2:
            self.notice="Одновременное поражение · ничья"
        else:
            winner=1-dead[0]
            self.hp[winner]=min(MAX_ENERGY,self.hp[winner]+1)
            side="Белые" if winner else "Чёрные"
            self.notice=f"{side} выиграли бой за энергию · сердца: {self.hp[winner]}/{MAX_ENERGY}"

    def end_circuit(self,scores):
        if not self.event or self.event["kind"]!="maze": return
        self.event=None
        self.notice="Лабиринт · %d : %d"%(scores[1],scores[0])
        if scores[0]!=scores[1]:
            winner=int(scores[1]>scores[0])
            self.hp[winner]=min(MAX_ENERGY,self.hp[winner]+2)
            self.notice+=" · победа "+("белых" if winner else "чёрных")

    def move(self, uci):
        if self.result or self.event:
            return False
        try:
            move = self.board.parse_uci(uci)
        except (ValueError, TypeError, AttributeError):
            return False
        if not move:
            return False
        if self.qte and self.board.is_capture(move):
            piece = chess.PAWN if self.board.is_en_passant(move) else self.board.piece_type_at(move.to_square)
            wins=self.capture_wins[self.board.turn].get(piece,0)
            if wins >= (3 if piece==chess.PAWN else 1):
                self.challenge("qte", uci)
            else:
                self.challenge("capture_boss", uci)
                self.event.update(piece=chess.piece_symbol(piece), white=not self.board.turn)
        else:
            self.commit(move)
        return True

    def commit(self, move):
        prefix = str(self.board.fullmove_number) + "." if self.board.turn else ""
        self.history.append(prefix + self.board.san(move))
        self.board.push(move)
        outcome = self.board.outcome()
        if outcome:
            if outcome.winner is None:
                self.result = "Ничья"
            else:
                if self.board.turn in self.primal_rewinds:
                    self.result="Мат · победа "+("чёрных" if self.board.turn else "белых")
                    return
                self.challenge("mate")
                if not self.undertale:
                    checkers=self.board.checkers()
                    square=move.to_square if move.to_square in checkers else next(iter(checkers))
                    self.event.update(primal=True,piece=self.board.piece_at(square).symbol().lower(),white=not self.board.turn)

    def finish(self, event_id, success):
        if self.result or not self.event or self.event["kind"] not in ("qte","mate","external","capture_boss") or self.event["id"] != event_id:
            return False
        event, self.event = self.event, None
        if event["kind"]=="mate":
            if success:
                if event.get("primal"):self.primal_rewinds.add(self.board.turn)
                for _ in range(min(5,len(self.board.move_stack))):
                    self.board.pop()
                    self.history.pop()
            else:
                self.result="Мат · победа " + ("чёрных" if self.board.turn else "белых")
        elif success and event["kind"] in ("qte","capture_boss"):
            if event["kind"]=="capture_boss":
                wins=self.capture_wins[self.board.turn]
                piece=chess.Piece.from_symbol(event["piece"]).piece_type
                wins[piece]=wins.get(piece,0)+1
            self.commit(chess.Move.from_uci(event["move"]))
        elif success and event["kind"]=="external":
            side=self.board.turn
            self.hp[side]=min(MAX_ENERGY,self.hp[side]+1)
        elif not success:
            self.lose_hearts([int(self.board.turn)])
        return True

    def claim(self):
        if not self.event and not self.result and self.board.can_claim_draw():
            self.result = "Ничья по требованию"
            return True
        return False

    def state(self):
        return dict(notice=self.notice,charges=self.charges[:], delay=[max(0,t-time.monotonic()) for t in self.ready], fen=self.board.fen(), hp=self.hp[:], event=self.event, result=self.result,
                    history=self.history[:], last=self.board.peek().uci() if self.board.move_stack else "",
                    interval=self.interval, qte=self.qte, external=self.external,
                    claim=not self.result and not self.event and self.board.can_claim_draw())
