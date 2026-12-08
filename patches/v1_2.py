"""Add structured V1.2 journal hooks after the existing V1.1 patch."""
from pathlib import Path
root=Path("AlarmGuard-v1.0")
java=root/"app/src/main/java/tw/alarmguard"
def rep(s,a,b):
    if s.count(a)!=1: raise RuntimeError("Journal patch anchor mismatch: "+a[:140])
    return s.replace(a,b,1)
for name in ("JournalStore.java","JournalActivity.java"):
    (java/name).write_text((Path("patches/journal")/name).read_text(encoding="utf-8"),encoding="utf-8")
p=java/"GuardService.java"
s=p.read_text(encoding="utf-8")
s=rep(s,"static class Ring{String key;long start; boolean ending; Ring(String k,long t){key=k;start=t;}}",
"""long journalAlert=-1; String journalAlertEnd="警報停止";
 static class Ring{String key;long start,journalId; boolean ending; Ring(String k,long t,long j){key=k;start=t;journalId=j;}}
 Ring newRing(String pkg,String key,long t){return new Ring(key,t,JournalStore.begin(this,JournalStore.RING,pkg,System.currentTimeMillis()));}
 void journalFinish(Ring r,String result,String why){if(r!=null)JournalStore.finish(this,r.journalId,result,Math.max(0,(now()-r.start)/1000),why);}
 void journalInterrupt(String why){for(Ring r:rings.values())journalFinish(r,JournalStore.UNKNOWN,why);}""")
s=rep(s,"self=this;nm=getSystemService","self=this;JournalStore.recover(this);nm=getSystemService")
s=rep(s,"void disconnected(){rings.clear();","void disconnected(){journalInterrupt(\"通知監聽中斷\");rings.clear();")
if s.count("new Ring(key,t)")!=2: raise RuntimeError("Unexpected ring constructor count")
s=s.replace("new Ring(key,t)","newRing(pkg,key,t)")
s=rep(s,'rings.remove(pkg);if(t-suppressed.getOrDefault(pkg,-1000000L)<15000){Prefs.log(this,"IGNORE missed near manual action");return;}countFor(pkg,"明確未處理通知");',
'''rings.remove(pkg);if(t-suppressed.getOrDefault(pkg,-1000000L)<15000){journalFinish(r,JournalStore.UNKNOWN,"手動操作附近出現錯過通知，未採計");Prefs.log(this,"IGNORE missed near manual action");return;}
   if(r!=null)journalFinish(r,JournalStore.MISSED,"收到明確錯過通知");
   else if(t-lastMiss.getOrDefault(pkg,-1000000L)>=15000)JournalStore.observedMiss(this,pkg,"僅收到錯過通知，實際響鈴時間未知");
   countFor(pkg,"明確未處理通知");''')
s=rep(s,'if(kind.equals("dismiss"))reset("時鐘手動關閉");else Prefs.log(this,"SNOOZE confirmed; count retained");',
'''if(kind.equals("dismiss")){journalFinish(r,JournalStore.DISMISSED,"辨識到手動關閉");reset("時鐘手動關閉");}
 else {journalFinish(r,JournalStore.SNOOZED,"辨識到貪睡");Prefs.log(this,"SNOOZE confirmed; count retained");}''')
s=rep(s,'rings.remove(pkg);Prefs.log(this,"REMOVE user notification interaction: not equivalent to alarm dismiss; no count");',
'rings.remove(pkg);journalFinish(r,JournalStore.UNKNOWN,"通知被操作或清除，不能確認鬧鐘是否手動關閉");Prefs.log(this,"REMOVE user notification interaction: not equivalent to alarm dismiss; no count");')
s=rep(s,'rings.remove(pkg);Prefs.log(this,"REMOVE uncertain/system reason="+reason+" no count");',
'rings.remove(pkg);journalFinish(r,JournalStore.UNKNOWN,"系統移除通知，原因代碼 "+reason);Prefs.log(this,"REMOVE uncertain/system reason="+reason+" no count");')
s=rep(s,'if(infer)countFor(pkg,"推定逾時 "+sec+"秒 "+why);else Prefs.log(this,"UNCERTAIN no count duration="+sec+"s "+why);',
'''if(infer){journalFinish(r,JournalStore.INFERRED,"依原有監控條件推定逾時；非明確錯過通知");countFor(pkg,"推定逾時 "+sec+"秒 "+why);}
 else {journalFinish(r,JournalStore.UNKNOWN,"響鈴結束原因無法確認");Prefs.log(this,"UNCERTAIN no count duration="+sec+"s "+why);}''')
s=rep(s,"if(trigger)alarm(false);",'''if(trigger){
  if(!"手動模擬".equals(why))journalAlert=JournalStore.begin(this,JournalStore.ALERT,"",System.currentTimeMillis());
  journalAlertEnd="警報停止";alarm(false);
 }''')
s=rep(s,"void reset(String why){for(String pkg:rings.keySet())","void reset(String why){journalInterrupt(\"監控進度重置：\"+why);journalAlertEnd=why;for(String pkg:rings.keySet())")
s=rep(s,"*1000L){stopAlarm();counter.reset();","*1000L){journalAlertEnd=\"達到警報播放時限\";stopAlarm();counter.reset();")
s=rep(s,"void stopAlarm(){if(!alarming)return;alarming=false;",
'''void stopAlarm(){if(!alarming)return;
  if(journalAlert>0)JournalStore.finish(this,journalAlert,JournalStore.ENDED,Math.max(0,(now()-alertStart)/1000),journalAlertEnd);
  journalAlert=-1;journalAlertEnd="警報停止";alarming=false;''')
s=rep(s,"if(counter!=null){stopAlarm();hide();}","if(counter!=null){journalInterrupt(\"監控服務停止\");journalAlertEnd=\"監控服務停止\";stopAlarm();hide();}")
p.write_text(s,encoding="utf-8")
p=java/"MainActivity.java";s=p.read_text(encoding="utf-8")
s=rep(s,'title("鬧鐘守衛  V1.1");','title("鬧鐘守衛  V1.2");')
s=rep(s,'status=text("");section("監控操作"','status=text("");button("鬧鐘記錄簿",()->startActivity(new Intent(this,JournalActivity.class)));section("監控操作"')
p.write_text(s,encoding="utf-8")
p=root/"app/src/main/AndroidManifest.xml";s=p.read_text(encoding="utf-8")
s=rep(s,'        <activity android:name=".AlertActivity"','        <activity android:name=".JournalActivity" android:exported="false"/>\n        <activity android:name=".AlertActivity"')
p.write_text(s,encoding="utf-8")
p=root/"app/build.gradle";s=p.read_text(encoding="utf-8")
s=rep(s,"versionCode 2; versionName '1.1-test'","versionCode 3; versionName '1.2-test'")
p.write_text(s,encoding="utf-8")
print("Applied V1.2 structured local alarm journal.")
