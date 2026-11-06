#ifndef AZ03_SIMPLE_PANEL_MQH
#define AZ03_SIMPLE_PANEL_MQH
#include "Model.mqh"
string AZSimplePanelText(const AZSimpleStatus &status)
{
   string phase=!status.entries_enabled ? "TẠM DỪNG" : (status.ready ? "ĐANG CHẠY" : "CHỜ");
   return "AZ03 | "+phase+"\n"+status.reason+"\n"+
      (status.position=="" ? "Đang đối soát vị thế" : status.position)+" | "+(status.setup=="" ? "Chưa có thiết lập" : status.setup)+"\n"+
      "Vốn gốc 100.000 USD | Rủi ro giá tối đa 1.000 USD\n"+
      "Lot "+DoubleToString(status.lots,2)+" | SL "+DoubleToString(status.stop,2)+" | TP "+DoubleToString(status.target,2)+" (2,25R)\n"+
      (status.protection_ok ? "Bảo vệ: đang theo dõi M5" : "Bảo vệ: giữ SL/TP; chờ dữ liệu hoặc đối soát");
}
class CAZSimplePanel
{
private:
   string m_prefix,m_button; long m_chart; bool m_created;
public:
   CAZSimplePanel() { m_prefix="AZ03Simple."; m_button=m_prefix+"entries"; m_chart=0; m_created=false; }
   bool Create()
   {
      m_chart=ChartID();
      if(!ObjectCreate(m_chart,m_button,OBJ_BUTTON,0,0,0) && ObjectFind(m_chart,m_button)<0) return false;
      ObjectSetInteger(m_chart,m_button,OBJPROP_CORNER,CORNER_LEFT_UPPER);
      ObjectSetInteger(m_chart,m_button,OBJPROP_XDISTANCE,12); ObjectSetInteger(m_chart,m_button,OBJPROP_YDISTANCE,12);
      ObjectSetInteger(m_chart,m_button,OBJPROP_XSIZE,230); ObjectSetInteger(m_chart,m_button,OBJPROP_YSIZE,28);
      ObjectSetInteger(m_chart,m_button,OBJPROP_FONTSIZE,10); ObjectSetString(m_chart,m_button,OBJPROP_FONT,"Arial");
      ObjectSetInteger(m_chart,m_button,OBJPROP_SELECTABLE,false); ObjectSetInteger(m_chart,m_button,OBJPROP_HIDDEN,true);
      for(int i=0;i<6;i++)
      {
         string name=m_prefix+IntegerToString(i);
         if(!ObjectCreate(m_chart,name,OBJ_LABEL,0,0,0) && ObjectFind(m_chart,name)<0) return false;
         ObjectSetInteger(m_chart,name,OBJPROP_CORNER,CORNER_LEFT_UPPER);
         ObjectSetInteger(m_chart,name,OBJPROP_XDISTANCE,12); ObjectSetInteger(m_chart,name,OBJPROP_YDISTANCE,48+i*20);
         ObjectSetInteger(m_chart,name,OBJPROP_FONTSIZE,10); ObjectSetString(m_chart,name,OBJPROP_FONT,"Arial");
         ObjectSetInteger(m_chart,name,OBJPROP_SELECTABLE,false); ObjectSetInteger(m_chart,name,OBJPROP_HIDDEN,true);
      }
      m_created=true; return true;
   }
   void Render(const AZSimpleStatus &status)
   {
      if(!m_created && !Create()) { Comment(AZSimplePanelText(status)); return; }
      ObjectSetString(m_chart,m_button,OBJPROP_TEXT,status.entries_enabled ? "Tắt mở lệnh mới" : "Bật mở lệnh mới");
      ObjectSetInteger(m_chart,m_button,OBJPROP_BGCOLOR,status.entries_enabled ? clrDarkGreen : clrDimGray);
      ObjectSetInteger(m_chart,m_button,OBJPROP_COLOR,clrWhite); ObjectSetInteger(m_chart,m_button,OBJPROP_STATE,false);
      string lines[]; int n=StringSplit(AZSimplePanelText(status),'\n',lines);
      for(int i=0;i<6;i++)
      { string name=m_prefix+IntegerToString(i); ObjectSetString(m_chart,name,OBJPROP_TEXT,i<n ? lines[i] : "");
         ObjectSetInteger(m_chart,name,OBJPROP_COLOR,i==0 ? (status.ready && status.entries_enabled ? clrLimeGreen : clrOrange) : ChartGetInteger(m_chart,CHART_COLOR_FOREGROUND)); }
      ChartRedraw(m_chart);
   }
   bool IsToggle(const int id,const string name) { return id==CHARTEVENT_OBJECT_CLICK && name==m_button; }
   void Destroy()
   { ObjectDelete(m_chart,m_button); for(int i=0;i<6;i++) ObjectDelete(m_chart,m_prefix+IntegerToString(i)); m_created=false; Comment(""); }
};
#endif
