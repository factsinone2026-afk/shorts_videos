import chess, chess.engine, json, math
moves=json.load(open("moves.json"))
wp=lambda cp: 1/(1+math.exp(-0.00368*cp))
VAL={1:1,2:3,3:3,4:5,5:9,6:0}
eng=chess.engine.SimpleEngine.popen_uci("/home/claude/tts/stockfish/stockfish-ubuntu-x86-64-avx2"); eng.configure({"Threads":1,"Hash":128})
b=chess.Board(); BOOK=6
def mat(bd,c): return sum(VAL[p.piece_type] for p in bd.piece_map().values() if p.color==c)
for i,m in enumerate(moves):
    me=b.turn; mv=chess.Move.from_uci(m["uci"])
    if b.is_checkmate(): break
    info=eng.analyse(b,chess.engine.Limit(depth=16),multipv=2)
    best=info[0]["pv"][0]; sb=info[0]["score"].pov(me).score(mate_score=10000)
    s2=info[1]["score"].pov(me).score(mate_score=10000) if len(info)>1 else -10000
    nlegal=b.legal_moves.count(); was_check=b.is_check(); cap=b.is_capture(mv)
    b.push(mv)
    if b.is_checkmate(): sa=10000
    else: sa=eng.analyse(b,chess.engine.Limit(depth=16))["score"].pov(me).score(mate_score=10000)
    loss=max(0,(wp(sb)-wp(sa))*100)
    # sacrifice: after the move, opponent can win material net (simple: moved piece/attacked pieces hanging) -> use SEE-ish: compare material after best reply line
    sac=False
    if not b.is_checkmate():
        pv=eng.analyse(b,chess.engine.Limit(depth=14))["pv"][:4]
        bb=b.copy(); before=mat(bb,me)-mat(bb,not me)
        for x in pv: bb.push(x)
        after=mat(bb,me)-mat(bb,not me); sac = after <= before-2
    if i<BOOK: cls="book"
    elif mv==best:
        if sac and sa>-200: cls="brilliant"
        elif (wp(sb)-wp(s2))*100>=10 and not was_check and not cap and nlegal>1: cls="great"
        else: cls="best"
    elif loss<2: cls="excellent"
    elif loss<5: cls="good"
    elif loss<10: cls="inaccuracy"
    elif loss<20: cls="mistake"
    else: cls="blunder"
    m.update(cls=cls,loss=round(loss,1),ev=sa if me else -sa,best=b.copy().pop() and chess.Board().san if False else best.uci())
    print(i+1,m["san"],cls,round(loss,1),sa,"best",best.uci(),"sac",sac,flush=True)
json.dump(moves,open("moves.json","w"),ensure_ascii=False)
eng.quit()
