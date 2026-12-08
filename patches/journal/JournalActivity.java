package tw.alarmguard;
import android.app.*;
import android.os.*;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.view.*;
import android.widget.*;
import java.time.*;
import java.time.format.DateTimeFormatter;
import java.util.*;

public class JournalActivity extends Activity {
 LinearLayout root,entries;TextView dateLabel,summary;Button next;Spinner filter;
 LocalDate date=LocalDate.now();
 final DateTimeFormatter dateFormat=DateTimeFormatter.ofPattern("yyyy/MM/dd (EEE)",Locale.TAIWAN);
 final DateTimeFormatter clockFormat=DateTimeFormatter.ofPattern("HH:mm:ss",Locale.TAIWAN);
 int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
 TextView text(String value,int size,int color){
  TextView t=new TextView(this);t.setText(value);t.setTextSize(size);t.setTextColor(color);t.setPadding(0,dp(3),0,dp(3));return t;
 }
 Button button(String value,Runnable action){Button b=new Button(this);b.setText(value);b.setAllCaps(false);b.setOnClickListener(v->action.run());return b;}
 @Override public void onCreate(Bundle saved){
  super.onCreate(saved);
  if(saved!=null)try{date=LocalDate.parse(saved.getString("date"));}catch(Exception ignored){}
  root=new LinearLayout(this);root.setOrientation(1);root.setPadding(dp(16),dp(12),dp(16),dp(12));setContentView(root);
  if(Build.VERSION.SDK_INT>=35)root.setOnApplyWindowInsetsListener((v,i)->{android.graphics.Insets a=i.getInsets(WindowInsets.Type.systemBars());root.setPadding(dp(16)+a.left,dp(12)+a.top,dp(16)+a.right,dp(12)+a.bottom);return i;});
  LinearLayout head=new LinearLayout(this);head.setGravity(Gravity.CENTER_VERTICAL);
  head.addView(button("返回",this::finish));TextView title=text("鬧鐘記錄簿",22,0xff80cbc4);head.addView(title,new LinearLayout.LayoutParams(0,-2,1));head.addView(button("今日",()->{date=LocalDate.now();render();}));root.addView(head);
  LinearLayout nav=new LinearLayout(this);nav.setGravity(Gravity.CENTER_VERTICAL);
  nav.addView(button("‹",()->{date=date.minusDays(1);render();}));
  dateLabel=text("",17,Color.WHITE);dateLabel.setGravity(Gravity.CENTER);dateLabel.setOnClickListener(v->pickDate());dateLabel.setContentDescription("選擇日期");nav.addView(dateLabel,new LinearLayout.LayoutParams(0,-2,1));
  next=button("›",()->{if(date.isBefore(LocalDate.now()))date=date.plusDays(1);render();});nav.addView(next);root.addView(nav);
  summary=text("",15,0xffe1e6ed);summary.setPadding(dp(6),dp(8),dp(6),dp(8));root.addView(summary);
  LinearLayout controls=new LinearLayout(this);controls.setGravity(Gravity.CENTER_VERTICAL);
  filter=new Spinner(this);ArrayAdapter<String> adapter=new ArrayAdapter<>(this,android.R.layout.simple_spinner_item,new String[]{"全部紀錄","錯過／推定逾時","手動關閉／貪睡","待確認／不確定","強化警報"});adapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);filter.setAdapter(adapter);
  controls.addView(filter,new LinearLayout.LayoutParams(0,-2,1));controls.addView(button("更新",this::render));root.addView(controls);
  ScrollView scroll=new ScrollView(this);entries=new LinearLayout(this);entries.setOrientation(1);scroll.addView(entries);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
  root.addView(text("依實際偵測時間記錄；推定逾時與明確錯過分開。未監控期間及測試事件不補登。",12,0xffaeb7c4));
  root.addView(button("清除已結束的歷史紀錄",()->new AlertDialog.Builder(this).setTitle("清除全部歷史？").setMessage("將刪除所有日期中已結束的鬧鐘與警報紀錄，保留進行中的事件。此操作不影響監控設定或除錯紀錄。").setNegativeButton("取消",null).setPositiveButton("清除",(d,w)->{try{JournalStore.get(this).clearClosed();render();}catch(Exception e){Toast.makeText(this,"清除失敗",0).show();}}).show()));
  filter.setOnItemSelectedListener(new android.widget.AdapterView.OnItemSelectedListener(){public void onItemSelected(AdapterView<?> p,View v,int i,long l){render();}public void onNothingSelected(AdapterView<?> p){}});
  render();
 }
 void pickDate(){
  DatePickerDialog d=new DatePickerDialog(this,(v,y,m,day)->{date=LocalDate.of(y,m+1,day);render();},date.getYear(),date.getMonthValue()-1,date.getDayOfMonth());
  d.getDatePicker().setMaxDate(System.currentTimeMillis());d.show();
 }
 @Override protected void onResume(){super.onResume();if(entries!=null)render();}
 @Override protected void onSaveInstanceState(Bundle b){super.onSaveInstanceState(b);b.putString("date",date.toString());}
 String time(long ms){return Instant.ofEpochMilli(ms).atZone(ZoneId.systemDefault()).format(clockFormat);}
 String endTime(long ms){ZonedDateTime z=Instant.ofEpochMilli(ms).atZone(ZoneId.systemDefault());return z.toLocalDate().equals(date)?z.format(clockFormat):z.format(DateTimeFormatter.ofPattern("MM/dd HH:mm:ss"));}
 String label(JournalStore.Entry e){
  if(e.kind.equals(JournalStore.ALERT))return e.state.equals(JournalStore.OPEN)?"強化警報觸發中":e.state.equals(JournalStore.UNKNOWN)?"強化警報結果未知":"強化警報結束";
  switch(e.state){
   case JournalStore.OPEN:return "響鈴中／待確認";
   case JournalStore.DISMISSED:return "手動關閉";
   case JournalStore.SNOOZED:return "貪睡";
   case JournalStore.MISSED:return "明確錯過";
   case JournalStore.INFERRED:return "推定逾時";
   default:return "結果不確定";
  }
 }
 int color(JournalStore.Entry e){
  if(e.kind.equals(JournalStore.ALERT)||e.state.equals(JournalStore.MISSED))return 0xffff646a;
  if(e.state.equals(JournalStore.DISMISSED))return 0xff73d9a0;
  if(e.state.equals(JournalStore.SNOOZED))return 0xffffd65e;
  if(e.state.equals(JournalStore.INFERRED))return 0xffffa651;
  return 0xffb9c3ce;
 }
 boolean matches(JournalStore.Entry e,int i){
  if(i==0)return true;
  if(i==4)return e.kind.equals(JournalStore.ALERT);
  if(!e.kind.equals(JournalStore.RING))return false;
  if(i==1)return e.state.equals(JournalStore.MISSED)||e.state.equals(JournalStore.INFERRED);
  if(i==2)return e.state.equals(JournalStore.DISMISSED)||e.state.equals(JournalStore.SNOOZED);
  return e.state.equals(JournalStore.OPEN)||e.state.equals(JournalStore.UNKNOWN);
 }
 void render(){
  dateLabel.setText(date.format(dateFormat)+" ▾");next.setEnabled(date.isBefore(LocalDate.now()));entries.removeAllViews();
  ZoneId zone=ZoneId.systemDefault();long from=date.atStartOfDay(zone).toInstant().toEpochMilli(),to=date.plusDays(1).atStartOfDay(zone).toInstant().toEpochMilli();
  ArrayList<JournalStore.Entry> rows;
  try{rows=JournalStore.get(this).day(from,to);}catch(Exception e){summary.setText("無法讀取記錄簿");Prefs.log(this,"JOURNAL read error "+e);return;}
  int total=0,dismiss=0,snooze=0,miss=0,infer=0,unknown=0,alerts=0;
  for(JournalStore.Entry e:rows){
   if(e.kind.equals(JournalStore.ALERT)){alerts++;continue;}
   total++;
   switch(e.state){case JournalStore.DISMISSED:dismiss++;break;case JournalStore.SNOOZED:snooze++;break;case JournalStore.MISSED:miss++;break;case JournalStore.INFERRED:infer++;break;default:unknown++;}
  }
  summary.setText("原生鬧鐘 "+total+" 次　｜　強化警報 "+alerts+" 次\n手動關閉 "+dismiss+"　貪睡 "+snooze+"\n明確錯過 "+miss+"　推定逾時 "+infer+"　待確認／不確定 "+unknown);
  int visible=0,selected=filter.getSelectedItemPosition();
  for(JournalStore.Entry e:rows){
   if(!matches(e,selected))continue;visible++;
   LinearLayout card=new LinearLayout(this);card.setOrientation(1);card.setPadding(dp(12),dp(9),dp(12),dp(9));
   GradientDrawable bg=new GradientDrawable();bg.setColor(0xff222831);bg.setCornerRadius(dp(12));card.setBackground(bg);
   LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.bottomMargin=dp(8);entries.addView(card,lp);
   card.addView(text(time(e.start)+(e.observedOnly?"（收到錯過通知）":"")+"　"+label(e),17,color(e)));
   String timing=e.end>0&&!e.observedOnly?"結束 "+endTime(e.end):"";
   if(e.seconds>=0)timing+=(timing.isEmpty()?"":"　")+"觀測時長 "+e.seconds+" 秒";
   if(!timing.isEmpty())card.addView(text(timing,14,0xffe1e6ed));
   if(!e.detail.isEmpty())card.addView(text(e.detail,13,0xffc0c8d2));
   if(!e.source.isEmpty())card.addView(text("來源："+e.source,12,0xffaeb7c4));
  }
  if(visible==0)entries.addView(text(rows.isEmpty()?"這一天尚無紀錄":"沒有符合篩選條件的紀錄",16,0xffaeb7c4));
 }
}
