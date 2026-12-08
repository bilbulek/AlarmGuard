package tw.alarmguard;
import android.content.*;
import android.database.Cursor;
import android.database.sqlite.*;
import java.util.ArrayList;

final class JournalStore extends SQLiteOpenHelper {
 static final String RING="ring", ALERT="alert", OPEN="open", DISMISSED="dismissed", SNOOZED="snoozed", MISSED="missed", INFERRED="inferred", UNKNOWN="unknown", ENDED="ended";
 private static JournalStore instance;
 static synchronized JournalStore get(Context c){
  if(instance==null)instance=new JournalStore(c.getApplicationContext());
  return instance;
 }
 private JournalStore(Context c){super(c,"alarm_journal.db",null,1);}
 @Override public void onCreate(SQLiteDatabase db){
  db.execSQL("CREATE TABLE entries (id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, source TEXT NOT NULL, start_ms INTEGER NOT NULL, end_ms INTEGER NOT NULL DEFAULT 0, seconds INTEGER NOT NULL DEFAULT -1, state TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '', observed_only INTEGER NOT NULL DEFAULT 0)");
  db.execSQL("CREATE INDEX entries_time ON entries(start_ms)");
 }
 @Override public void onUpgrade(SQLiteDatabase db,int oldVersion,int newVersion){}
 static long begin(Context c,String kind,String source,long time){
  try{
   ContentValues v=new ContentValues();
   v.put("kind",kind);v.put("source",source);v.put("start_ms",time);v.put("state",OPEN);
   return get(c).getWritableDatabase().insertOrThrow("entries",null,v);
  }catch(Exception e){Prefs.log(c,"JOURNAL begin error "+e);return -1;}
 }
 static void finish(Context c,long id,String state,long seconds,String detail){
  if(id<1)return;
  try{
   ContentValues v=new ContentValues();
   v.put("end_ms",System.currentTimeMillis());v.put("seconds",seconds);v.put("state",state);v.put("detail",detail);
   get(c).getWritableDatabase().update("entries",v,"id=? AND state=?",new String[]{Long.toString(id),OPEN});
  }catch(Exception e){Prefs.log(c,"JOURNAL finish error "+e);}
 }
 static void observedMiss(Context c,String source,String detail){
  try{
   long now=System.currentTimeMillis();
   ContentValues v=new ContentValues();
   v.put("kind",RING);v.put("source",source);v.put("start_ms",now);v.put("end_ms",now);
   v.put("state",MISSED);v.put("detail",detail);v.put("observed_only",1);
   get(c).getWritableDatabase().insertOrThrow("entries",null,v);
  }catch(Exception e){Prefs.log(c,"JOURNAL missed error "+e);}
 }
 static void recover(Context c){
  try{
   ContentValues v=new ContentValues();v.put("state",UNKNOWN);v.put("detail","監控曾中斷，結束時間未知");
   get(c).getWritableDatabase().update("entries",v,"state=?",new String[]{OPEN});
  }catch(Exception e){Prefs.log(c,"JOURNAL recover error "+e);}
 }
 static final class Entry{
  String kind,source,state,detail;long start,end,seconds;boolean observedOnly;
 }
 ArrayList<Entry> day(long from,long to){
  ArrayList<Entry> list=new ArrayList<>();
  try(Cursor c=getReadableDatabase().query("entries",new String[]{"kind","source","state","detail","start_ms","end_ms","seconds","observed_only"},
        "start_ms>=? AND start_ms<?",new String[]{Long.toString(from),Long.toString(to)},null,null,"start_ms ASC,id ASC")){
   while(c.moveToNext()){
    Entry e=new Entry();e.kind=c.getString(0);e.source=c.getString(1);e.state=c.getString(2);e.detail=c.getString(3);e.start=c.getLong(4);e.end=c.getLong(5);e.seconds=c.getLong(6);e.observedOnly=c.getInt(7)!=0;list.add(e);
   }
  }
  return list;
 }
 int clearClosed(){return getWritableDatabase().delete("entries","state<>?",new String[]{OPEN});}
}
