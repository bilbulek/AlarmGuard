"""Apply V1.1 changes to the original V1.0 Android source archive."""
from pathlib import Path

root = Path("AlarmGuard-v1.0")
java = root / "app/src/main/java/tw/alarmguard"

def replace(s, old, new):
    if s.count(old) != 1:
        raise RuntimeError("Expected exactly one patch anchor: " + old[:100])
    return s.replace(old, new, 1)

p = java / "GuardService.java"
s = p.read_text(encoding="utf-8")
s = replace(s, "boolean dragging;", "boolean dragging; View dropTarget;")
a = s.index(" void show(){")
b = s.index(" void alarm(boolean isTest)", a)
s = s[:a] + """ void show(){
  if(!Settings.canDrawOverlays(this))return;
  int p=alarming?100:counter.percent(limit());
  int color=p<=25?0xff73d9a0:p<=50?0xffffd65e:p<=75?0xffffa651:0xffff646a;
  String icon=p<=25?"🔔":p<=50?"♬":p<100?"⚠":"🚨";
  int scale=n("size",100);
  if(overlay==null){
   LinearLayout l=new LinearLayout(this);
   l.setGravity(Gravity.CENTER);
   l.setPadding(dp(14),dp(8),dp(14),dp(8));
   l.setMinimumHeight(dp(48));
   GradientDrawable bg=new GradientDrawable();
   bg.setColor(0xff222831);bg.setCornerRadius(dp(30));bg.setStroke(dp(1),0xff505963);
   l.setBackground(bg);
   label=new TextView(this);
   label.setTextSize(18*scale/100f);label.setGravity(Gravity.CENTER);
   l.addView(label);
   l.setContentDescription("警報進度，拖至底部關閉區並放手可重置");
   lp=new WindowManager.LayoutParams(-2,-2,WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
       WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,PixelFormat.TRANSLUCENT);
   lp.gravity=Gravity.TOP|Gravity.LEFT;
   lp.x=n("x",dp(12));lp.y=n("y",dp(56));lp.alpha=n("opacity",90)/100f;
   overlay=l;
   l.setOnTouchListener((v,e)->{
    switch(e.getActionMasked()){
     case MotionEvent.ACTION_DOWN:
      downX=e.getRawX();downY=e.getRawY();startX=lp.x;startY=lp.y;dragging=false;return true;
     case MotionEvent.ACTION_MOVE:
      float dx=e.getRawX()-downX,dy=e.getRawY()-downY;
      if(!dragging && Math.abs(dx)+Math.abs(dy)>ViewConfiguration.get(this).getScaledTouchSlop()){
       dragging=true;showDropTarget();
      }
      if(dragging){
       android.util.DisplayMetrics m=getResources().getDisplayMetrics();
       lp.x=Math.max(0,Math.min(Math.max(0,m.widthPixels-overlay.getWidth()),startX+(int)dx));
       lp.y=Math.max(0,Math.min(Math.max(0,m.heightPixels-overlay.getHeight()),startY+(int)dy));
       try{wm.updateViewLayout(overlay,lp);}catch(Exception ignored){}
       paintDropTarget(inDropTarget(e.getRawX(),e.getRawY()));
      }
      return true;
     case MotionEvent.ACTION_UP:
      boolean close=dragging&&inDropTarget(e.getRawX(),e.getRawY());
      dragging=false;hideDropTarget();
      if(close){
       // Keep the last usable position, not the temporary dismissal location.
       reset("懸浮視窗拖曳關閉");
      }else{
       Prefs.p(this).edit().putInt("x",lp.x).putInt("y",lp.y).apply();
      }
      return true;
     case MotionEvent.ACTION_CANCEL:
      dragging=false;hideDropTarget();
      lp.x=startX;lp.y=startY;
      try{wm.updateViewLayout(overlay,lp);}catch(Exception ignored){}
      return true;
     default:return true;
    }
   });
   try{wm.addView(overlay,lp);}catch(Exception e){overlay=null;label=null;Prefs.log(this,"OVERLAY failed "+e);return;}
   l.post(()->{
    if(overlay!=l||dragging)return;
    android.util.DisplayMetrics m=getResources().getDisplayMetrics();
    lp.x=Math.max(0,Math.min(lp.x,Math.max(0,m.widthPixels-l.getWidth())));
    lp.y=Math.max(0,Math.min(lp.y,Math.max(0,m.heightPixels-l.getHeight())));
    try{wm.updateViewLayout(l,lp);}catch(Exception ignored){}
   });
  }
  label.setTextColor(color);label.setText(icon+"  "+p+"%"+(alarming?"  警報":""));
 }
 void showDropTarget(){
  if(dropTarget!=null)return;
  TextView target=new TextView(this);
  target.setText("拖至此處關閉");target.setTextSize(16);target.setTextColor(Color.WHITE);
  target.setGravity(Gravity.CENTER);target.setPadding(dp(18),dp(12),dp(18),dp(12));
  WindowManager.LayoutParams params=new WindowManager.LayoutParams(dp(210),dp(76),
       WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
       WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE|WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE,
       PixelFormat.TRANSLUCENT);
  params.gravity=Gravity.BOTTOM|Gravity.CENTER_HORIZONTAL;params.y=dp(52);
  dropTarget=target;paintDropTarget(false);
  try{wm.addView(target,params);}catch(Exception e){dropTarget=null;Prefs.log(this,"DROP TARGET failed "+e);}
 }
 void paintDropTarget(boolean active){
  if(dropTarget==null)return;
  GradientDrawable bg=new GradientDrawable();
  bg.setColor(active?0xffa92e3b:0xff343941);bg.setCornerRadius(dp(38));
  bg.setStroke(dp(2),active?0xffffa1a8:0xffb6bdc8);
  dropTarget.setBackground(bg);
  ((TextView)dropTarget).setText(active?"放手關閉・進度歸零":"拖至此處關閉");
 }
 boolean inDropTarget(float x,float y){
  if(dropTarget==null||dropTarget.getWidth()==0||dropTarget.getHeight()==0)return false;
  int[] pos=new int[2];dropTarget.getLocationOnScreen(pos);
  return x>=pos[0]&&x<=pos[0]+dropTarget.getWidth()
      &&y>=pos[1]&&y<=pos[1]+dropTarget.getHeight();
 }
 void hideDropTarget(){
  if(dropTarget!=null){try{wm.removeView(dropTarget);}catch(Exception ignored){}dropTarget=null;}
 }
 void hide(){
  dragging=false;hideDropTarget();
  if(overlay!=null){try{wm.removeView(overlay);}catch(Exception ignored){}overlay=null;label=null;}
 }
""" + s[b:]
s = replace(s, 'if(b("vibrate",true))try{vibrator=getSystemService(Vibrator.class);if(vibrator!=null&&vibrator.hasVibrator())vibrator.vibrate(VibrationEffect.createWaveform(new long[]{0,450,350,450,1100},0),new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ALARM).build());}catch(Exception e){Prefs.log(this,"VIB error "+e);}', '''String vibration=Prefs.s(this,"vibration_mode",b("vibrate",true)?"interval":"off");
  if(!"off".equals(vibration))try{
   vibrator=getSystemService(Vibrator.class);
   if(vibrator!=null&&vibrator.hasVibrator()){
    long[] pattern="continuous".equals(vibration)?new long[]{0,1000}:new long[]{0,450,350,450,1100};
    vibrator.vibrate(VibrationEffect.createWaveform(pattern,0),new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ALARM).build());
    Prefs.log(this,"VIB mode="+vibration);
   }
  }catch(Exception e){Prefs.log(this,"VIB error "+e);}''')
p.write_text(s, encoding="utf-8")

p = java / "MainActivity.java"
s = p.read_text(encoding="utf-8")
s = replace(s,"LinearLayout root; TextView status,permissions,sound;", "LinearLayout root, content; RadioGroup vibrationModes; final Map<View,LinearLayout> fieldSections=new HashMap<>(); final Map<LinearLayout,Button> sectionHeaders=new HashMap<>(); final Map<LinearLayout,String> sectionKeys=new HashMap<>(),sectionNames=new HashMap<>(); TextView status,permissions,sound;")
s = replace(s,'title("鬧鐘守衛  V1.0");','content=root;title("鬧鐘守衛  V1.1");')
s = replace(s,'status=text("");button("啟動監控／套用設定"', 'status=text("");section("監控操作","monitor",true);button("啟動監控／套用設定"')
for name,key,expanded in [
    ("權限與時鐘來源","permissions",False),
    ("警報觸發條件","trigger",True),
    ("懸浮視窗","overlay",True),
    ("強化警報","alarm",True),
    ("除錯紀錄","debug",False)
]:
    s=replace(s,'title("'+name+'");','section("'+name+'","'+key+'",'+str(expanded).lower()+');')
s=replace(s,"root.addView(packages);","content.addView(packages);fieldSections.put(packages,content);")
s=replace(s,'button("恢復預設懸浮位置"', 'text("拖曳可調整位置；拖至螢幕底部關閉區並放手可停止警報及清除進度。");button("恢復預設懸浮位置"')
s=replace(s,'toggle("vibrate","間歇震動",true);','vibrationOptions();')
s=replace(s,'toggle("boot","開機後自動恢復監控",true);button("儲存／套用設定",()->{if(save()){refresh();Toast.makeText(this,"已儲存",0).show();}});button("手動測試警報', 'section("系統與背景執行","system",false);toggle("boot","開機後自動恢復監控",true);section("功能測試","test",false);button("手動測試警報')
s=replace(s,'text("本測試版非安全或緊急呼叫設備', 'content=root;button("儲存／套用設定",()->{if(save()){refresh();Toast.makeText(this,"已儲存",0).show();}});text("本測試版非安全或緊急呼叫設備')
s=replace(s,'root.addView(t);return t;', 'content.addView(t);return t;')
s=replace(s,'root.addView(b,new LinearLayout.LayoutParams(-1,-2));','content.addView(b,new LinearLayout.LayoutParams(-1,-2));')
s=replace(s,'root.addView(e);nums.put(key,e);','content.addView(e);fieldSections.put(e,content);nums.put(key,e);')
s=replace(s,'root.addView(s);toggles.put(key,s);','content.addView(s);toggles.put(key,s);')
s=replace(s,'en.getValue().setError("範圍 "+lo+"–"+hi);','reveal(en.getValue());en.getValue().setError("範圍 "+lo+"–"+hi);')
s=replace(s,'if(p.isEmpty()){packages.setError','if(p.isEmpty()){reveal(packages);packages.setError')
s=replace(s,'e.putString("packages",p).apply();','int checked=vibrationModes.getCheckedRadioButtonId();String mode=checked==21?"continuous":checked==20?"off":"interval";e.putString("vibration_mode",mode).putBoolean("vibrate",!"off".equals(mode));e.putString("packages",p).apply();')
anchor=' void title(String s)'
idx=s.index(anchor)
s=s[:idx]+''' void section(String name,String key,boolean defaultOpen){
  Button header=new Button(this);header.setAllCaps(false);header.setTextSize(18);
  header.setGravity(Gravity.CENTER_VERTICAL|Gravity.LEFT);
  header.setTextColor(0xff80cbc4);
  root.addView(header,new LinearLayout.LayoutParams(-1,-2));
  LinearLayout body=new LinearLayout(this);body.setOrientation(LinearLayout.VERTICAL);
  root.addView(body,new LinearLayout.LayoutParams(-1,-2));
  sectionHeaders.put(body,header);sectionKeys.put(body,key);sectionNames.put(body,name);
  setSection(body,Prefs.b(this,"section_"+key,defaultOpen),false);
  header.setOnClickListener(v->setSection(body,body.getVisibility()!=View.VISIBLE,true));
  content=body;
 }
 void setSection(LinearLayout body,boolean open,boolean remember){
  body.setVisibility(open?View.VISIBLE:View.GONE);
  Button header=sectionHeaders.get(body);String name=sectionNames.get(body);
  header.setText((open?"▾  ":"▸  ")+name);
  header.setContentDescription(name+(open?"，已展開，點擊收起":"，已收起，點擊展開"));
  if(remember)Prefs.p(this).edit().putBoolean("section_"+sectionKeys.get(body),open).apply();
 }
 void reveal(View field){
  LinearLayout body=fieldSections.get(field);
  if(body!=null&&sectionHeaders.containsKey(body))setSection(body,true,true);
 }
 void vibrationOptions(){
  text("警報震動模式");
  vibrationModes=new RadioGroup(this);vibrationModes.setOrientation(RadioGroup.VERTICAL);
  String[] labels={"關閉震動","間歇震動","持續震動"};
  for(int i=0;i<labels.length;i++){
   RadioButton rb=new RadioButton(this);rb.setId(20+i);rb.setText(labels[i]);
   vibrationModes.addView(rb,new RadioGroup.LayoutParams(-1,-2));
  }
  String mode=Prefs.s(this,"vibration_mode",Prefs.b(this,"vibrate",true)?"interval":"off");
  vibrationModes.check("continuous".equals(mode)?21+1:"off".equals(mode)?20:21);
  content.addView(vibrationModes);
 }
''' + s[idx:]
# IDs 20=off, 21=interval, 22=continuous.
s=replace(s,'checked==21?"continuous"','checked==22?"continuous"')
s=replace(s,'?21+1:', '?22:')
p.write_text(s,encoding="utf-8")

p=root/"app/build.gradle"
s=p.read_text(encoding="utf-8")
s=replace(s,"versionCode 1; versionName '1.0-test'","versionCode 2; versionName '1.1-test'")
p.write_text(s,encoding="utf-8")
print("Applied AlarmGuard V1.1 patch: drag to dismiss, exclusive vibration modes, collapsible menus.")
