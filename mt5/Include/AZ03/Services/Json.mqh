#ifndef AZ03_SERVICES_JSON_MQH
#define AZ03_SERVICES_JSON_MQH
#include "../Wire.mqh"
// Bounded strict JSON. Numeric lexemes never pass through double for IDs.
struct AZJsonNode { string key,type,text; int parent,start,end; };
class CAZServiceJson
{
private:
   string m_text; int m_at; AZJsonNode m_nodes[];
   ushort Ch() { return m_at<StringLen(m_text) ? StringGetCharacter(m_text,m_at) : 0; }
   void WS() { while(Ch()==32 || Ch()==9 || Ch()==10 || Ch()==13) m_at++; }
   int Hex(const ushort c) { if(c>='0' && c<='9') return c-'0'; if(c>='a' && c<='f') return c-'a'+10; if(c>='A' && c<='F') return c-'A'+10; return -1; }
   bool Unit(ushort &c)
   {
      if(m_at>=StringLen(m_text)) return false;
      c=StringGetCharacter(m_text,m_at++);
      if(c=='\\')
      {
         ushort e=Ch(); m_at++;
         if(e=='"' || e=='\\' || e=='/') c=e;
         else if(e=='b') c=8; else if(e=='f') c=12; else if(e=='n') c=10; else if(e=='r') c=13; else if(e=='t') c=9;
         else if(e=='u') { int value=0; for(int i=0;i<4;i++) { int h=Hex(Ch()); if(h<0) return false; value=value*16+h; m_at++; } c=(ushort)value; }
         else return false;
      }
      else if(c<32 || c=='"') return false;
      return true;
   }
   bool Str(string &value)
   {
      value=""; if(Ch()!='"') return false; m_at++;
      while(Ch()!='"')
      {
         ushort c; if(!Unit(c)) return false;
         if(c>=0xdc00 && c<=0xdfff) return false;
         value+=ShortToString(c);
         if(c>=0xd800 && c<=0xdbff) { ushort low; if(!Unit(low) || low<0xdc00 || low>0xdfff) return false; value+=ShortToString(low); }
      }
      m_at++; return true;
   }
   bool Value(const int parent,const string key,const int depth,int &index)
   {
      WS(); int n=ArraySize(m_nodes); if(n>=4096 || depth>24) return false;
      ArrayResize(m_nodes,n+1); index=n; m_nodes[n].parent=parent; m_nodes[n].key=key; m_nodes[n].start=m_at;
      ushort c=Ch(); string type="",value="";
      if(c=='{' || c=='[')
      {
         bool object=c=='{'; type=object ? "object" : "array"; m_at++; WS(); ushort close=object ? '}' : ']';
         if(Ch()!=close) while(true)
         {
            string field=""; if(object) { if(!Str(field)) return false; WS(); if(Ch()!=':') return false; m_at++;
               for(int j=n+1;j<ArraySize(m_nodes);j++) if(m_nodes[j].parent==n && m_nodes[j].key==field) return false; }
            int child; if(!Value(n,field,depth+1,child)) return false; WS(); if(Ch()==close) break;
            if(Ch()!=',') return false; m_at++; WS();
         }
         m_at++;
      }
      else if(c=='"') { type="string"; if(!Str(value)) return false; }
      else if(StringSubstr(m_text,m_at,4)=="true") { type="bool"; value="true"; m_at+=4; }
      else if(StringSubstr(m_text,m_at,5)=="false") { type="bool"; value="false"; m_at+=5; }
      else if(StringSubstr(m_text,m_at,4)=="null") { type="null"; m_at+=4; }
      else
      {
         type="number"; int begin=m_at;
         if(Ch()=='-') m_at++;
         if(Ch()=='0') m_at++; else { if(Ch()<'1' || Ch()>'9') return false; while(Ch()>='0' && Ch()<='9') m_at++; }
         if(Ch()=='.') { m_at++; if(Ch()<'0' || Ch()>'9') return false; while(Ch()>='0' && Ch()<='9') m_at++; }
         if(Ch()=='e' || Ch()=='E') { m_at++; if(Ch()=='+' || Ch()=='-') m_at++; if(Ch()<'0' || Ch()>'9') return false; while(Ch()>='0' && Ch()<='9') m_at++; }
         value=StringSubstr(m_text,begin,m_at-begin);
      }
      m_nodes[n].type=type; m_nodes[n].text=value; m_nodes[n].end=m_at; return true;
   }
public:
   bool Parse(const string text) { m_text=text; m_at=0; ArrayResize(m_nodes,0); int root; if(StringLen(text)>1048576 || !Value(-1,"",0,root)) return false; WS(); return m_at==StringLen(text); }
   int Find(const int parent,const string key) { for(int i=0;i<ArraySize(m_nodes);i++) if(m_nodes[i].parent==parent && m_nodes[i].key==key) return i; return -1; }
   // S3: ordered child access for JSON arrays, whose elements all carry an
   // empty key and therefore cannot be addressed with Find() alone.
   int ChildCount(const int parent) { int n=0; for(int i=0;i<ArraySize(m_nodes);i++) if(m_nodes[i].parent==parent) n++; return n; }
   int Child(const int parent,const int ordinal) { int n=0; for(int i=0;i<ArraySize(m_nodes);i++) if(m_nodes[i].parent==parent) { if(n==ordinal) return i; n++; } return -1; }
   string Type(const int i) { return i>=0 && i<ArraySize(m_nodes) ? m_nodes[i].type : ""; }
   string Text(const int i) { return i>=0 && i<ArraySize(m_nodes) ? m_nodes[i].text : ""; }
   string Raw(const int i) { return i>=0 && i<ArraySize(m_nodes) ? StringSubstr(m_text,m_nodes[i].start,m_nodes[i].end-m_nodes[i].start) : ""; }
   bool String(const int parent,const string key,string &text) { int i=Find(parent,key); if(Type(i)!="string") return false; text=Text(i); return true; }
   bool Integer(const int parent,const string key,long &value)
   {
      int i=Find(parent,key); string s=Text(i); if(Type(i)!="number" || !AZDigits(s) || StringLen(s)>19 || (StringLen(s)==19 && StringCompare(s,"9223372036854775807")>0)) return false;
      value=StringToInteger(s); return true;
   }
   bool Only(const int parent,const string allowed) { for(int i=0;i<ArraySize(m_nodes);i++) if(m_nodes[i].parent==parent && StringFind("|"+allowed+"|","|"+m_nodes[i].key+"|")<0) return false; return true; }
};
#endif
