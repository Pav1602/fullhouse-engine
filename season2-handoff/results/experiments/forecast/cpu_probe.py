import sys, time, json, importlib.util
sys.path.insert(0, "/bot")
t=time.process_time(); w=time.time()
spec = importlib.util.spec_from_file_location("b", "/bot/bot.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
print("import cpu %.2f wall %.2f" % (time.process_time()-t, time.time()-w))
def st(street, cards, board, owed, cur, pot, can_check):
    pl=[{"seat":i,"bot_id":"p%d"%i,"stack":10000,"state":"active","is_folded":False,"is_all_in":False,"bet_this_street":0,"hole_cards":None} for i in range(6)]
    return {"type":"action_request","hand_id":"h1","street":street,"seat_to_act":0,"pot":pot,"community_cards":board,"current_bet":cur,"min_raise_to":max(cur*2,200),"amount_owed":owed,"can_check":can_check,"your_cards":cards,"your_stack":9900,"your_bet_this_street":0,"players":pl,"action_log":[],"match_action_log":[]}
for s in (st("preflop",["As","Kd"],[],300,300,450,False), st("preflop",["7h","2c"],[],100,100,150,False), st("flop",["As","Kd"],["Ad","7c","2h"],200,200,700,False), st("turn",["9s","9d"],["Ad","7c","2h","Kc"],0,0,800,True), st("river",["9s","9d"],["Ad","7c","2h","Kc","3d"],400,400,1600,False)):
    t=time.process_time(); w=time.time(); r=m.decide(s)
    print(s["street"], r, "cpu %.2f wall %.2f" % (time.process_time()-t, time.time()-w))
