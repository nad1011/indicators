#ifndef AZ03_IDENTITY_MQH
#define AZ03_IDENTITY_MQH
#include "Types.mqh"
// Finite shortest roundtrip, with Python's fixed/scientific thresholds. Tokens
// carry decimal lexemes so integers never transit through an IEEE double.
bool AZPythonFloat(const double value,string &text,AZError &error)
{
   text="";
   if(!MathIsValidNumber(value))
      return AZFail(error,"unsupported_float","finite double required");
   string candidate="";
   for(int precision=1;precision<=17;precision++)
   {
      candidate=StringFormat("%.*g",precision,value);
      if(StringToDouble(candidate)==value) break;
   }
   if(StringToDouble(candidate)!=value)
      return AZFail(error,"unsupported_float","no exact roundtrip representation");
   bool negative=(StringSubstr(candidate,0,1)=="-");
   if(negative) candidate=StringSubstr(candidate,1);
   int e=StringFind(candidate,"e");
   if(e<0) e=StringFind(candidate,"E");
   int exponent=0;
   if(e>=0) { exponent=(int)StringToInteger(StringSubstr(candidate,e+1));
              candidate=StringSubstr(candidate,0,e); }
   int dot=StringFind(candidate,".");
   if(dot<0) dot=StringLen(candidate);
   string digits=candidate; StringReplace(digits,".","");
   int decimal=dot+exponent;
   while(StringLen(digits)>1 && StringSubstr(digits,0,1)=="0")
   { digits=StringSubstr(digits,1); decimal--; }
   while(StringLen(digits)>1 && StringSubstr(digits,StringLen(digits)-1)=="0")
      digits=StringSubstr(digits,0,StringLen(digits)-1);
   int power=decimal-1;
   if(digits=="0") text="0.0";
   else if(power < -4 || power>=16)
   {
      text=StringSubstr(digits,0,1);
      if(StringLen(digits)>1) text+="."+StringSubstr(digits,1);
      text+="e"+(power<0 ? "-" : "+");
      string exp=IntegerToString((long)MathAbs(power));
      if(StringLen(exp)<2) exp="0"+exp;
      text+=exp;
   }
   else if(decimal<=0)
   {
      text="0.";
      for(int i=0;i < -decimal;i++) text+="0";
      text+=digits;
   }
   else if(decimal>=StringLen(digits))
   {
      text=digits;
      while(StringLen(text)<decimal) text+="0";
      text+=".0";
   }
   else text=StringSubstr(digits,0,decimal)+"."+StringSubstr(digits,decimal);
   if(negative) text="-"+text;
   return true;
}
bool AZIntegerLexeme(const string value)
{
   int n=StringLen(value),start=(StringSubstr(value,0,1)=="-" ? 1 : 0);
   if(n<=start || (n-start>1 && StringSubstr(value,start,1)=="0") || value=="-0") return false;
   for(int i=start;i<n;i++)
      if(StringGetCharacter(value,i)<'0' || StringGetCharacter(value,i)>'9') return false;
   return true;
}
bool AZPythonString(const string value,string &text,AZError &error)
{
   // Python prefers single quotes unless only single quotes need escaping.
   string quote=(StringFind(value,"'")>=0 && StringFind(value,"\"")<0) ? "\"" : "'";
   text=quote;
   for(int i=0;i<StringLen(value);i++)
   {
      ushort c=StringGetCharacter(value,i);
      if(c==0) return AZFail(error,"unsupported_string","embedded NUL is unsupported");
      string ch=ShortToString(c);
      if(ch==quote || ch=="\\") text+="\\"+ch;
      else if(c==10) text+="\\n";
      else if(c==13) text+="\\r";
      else if(c==9) text+="\\t";
      else if(c<32 || (c>=127 && c<=159)) text+=StringFormat("\\x%02x",(int)c);
      else if(c>=0xd800 && c<=0xdfff)
         return AZFail(error,"unsupported_string","surrogate representation unsupported");
      else if(c>=160)
         return AZFail(error,"unsupported_string","non-ASCII nested repr requires a declared Unicode printability table");
      else text+=ch;
   }
   text+=quote; return true;
}
string AZRuleFields(const string name)
{
   if(name=="DeliveryRule") return "activation:str";
   if(name=="SignalRule") return "h1_pivot_width:int|h1_hours:int|zone_bars:int|sweep_bars:int|sweep_required:bool|entry_mode:str";
   if(name=="BlockRule") return "entry:str";
   if(name=="RegionalRule") return "mode:str|lookback:int|buffer_atr:float";
   if(name=="RangeRule") return "entry:str|trend_filter:bool";
   if(name=="BookRule") return "sources:str|full_sweep:bool|cash_only:bool";
   if(name=="M5ProtectionRule") return "mode:str";
   if(name=="TrendGateRule") return "s04:bool|opening:bool";
   return "";
}
bool AZPythonDatetime(const string value,const bool nested,string &text,AZError &error)
{
   // Explicitly declared fixed-offset datetime forms, including microseconds.
   int n=StringLen(value);
   if(n!=25 && n!=32) return AZFail(error,"unsupported_datetime","ISO offset datetime required");
   int offset=n-6;
   if(StringSubstr(value,4,1)!="-" || StringSubstr(value,7,1)!="-" ||
      StringSubstr(value,10,1)!="T" || StringSubstr(value,13,1)!=":" ||
      StringSubstr(value,16,1)!=":" || StringSubstr(value,offset+3,1)!=":" ||
      (StringSubstr(value,offset,1)!="+" && StringSubstr(value,offset,1)!="-"))
      return AZFail(error,"unsupported_datetime","declared datetime syntax required");
   int starts[]={0,5,8,11,14,17,offset+1,offset+4};
   int widths[]={4,2,2,2,2,2,2,2};
   for(int j=0;j<8;j++) for(int k=0;k<widths[j];k++)
   {
      ushort c=StringGetCharacter(value,starts[j]+k);
      if(c<'0' || c>'9') return AZFail(error,"unsupported_datetime","digits required");
   }
   int year=(int)StringToInteger(StringSubstr(value,0,4));
   int month=(int)StringToInteger(StringSubstr(value,5,2));
   int day=(int)StringToInteger(StringSubstr(value,8,2));
   int hour=(int)StringToInteger(StringSubstr(value,11,2));
   int minute=(int)StringToInteger(StringSubstr(value,14,2));
   int second=(int)StringToInteger(StringSubstr(value,17,2));
   int oh=(int)StringToInteger(StringSubstr(value,offset+1,2));
   int om=(int)StringToInteger(StringSubstr(value,offset+4,2));
   if(oh==0 && om==0 && StringSubstr(value,offset,1)=="-")
      return AZFail(error,"unsupported_datetime","noncanonical negative zero UTC offset");
   int days[]={31,28,31,30,31,30,31,31,30,31,30,31};
   if(year%4==0 && (year%100!=0 || year%400==0)) days[1]=29;
   if(year<1 || month<1 || month>12 || day<1 || day>days[month-1] ||
      hour>23 || minute>59 || second>59 || oh>23 || om>59)
      return AZFail(error,"unsupported_datetime","out of range datetime");
   int micros=0;
   if(n==32)
   {
      if(StringSubstr(value,19,1)!=".") return AZFail(error,"unsupported_datetime","microsecond separator");
      for(int i=20;i<26;i++) if(StringGetCharacter(value,i)<'0' || StringGetCharacter(value,i)>'9')
         return AZFail(error,"unsupported_datetime","microsecond digits");
      micros=(int)StringToInteger(StringSubstr(value,20,6));
      if(micros==0) return AZFail(error,"unsupported_datetime","noncanonical zero microseconds");
   }
   if(!nested)
   { text=value; StringSetCharacter(text,10,' '); return true; }
   text=StringFormat("datetime.datetime(%d, %d, %d, %d, %d",year,month,day,hour,minute);
   if(second!=0 || micros!=0) text+=", "+IntegerToString(second);
   if(micros!=0) text+=", "+IntegerToString(micros);
   text+=", tzinfo=datetime.timezone.";
   if(oh==0 && om==0) text+="utc)";
   else
   {
      text=StringSubstr(text,0,StringLen(text)-1)+"(datetime.timedelta(";
      int seconds=(oh*60+om)*60;
      if(StringSubstr(value,offset,1)=="-") text+="days=-1, seconds="+IntegerToString(86400-seconds);
      else text+="seconds="+IntegerToString(seconds);
      text+=")))";
   }
   return true;
}
bool AZReadPython(const AZIdentityToken &tokens[],int &index,const bool nested,
                  const int depth,string &text,AZError &error)
{
   text="";
   if(depth>32 || index>=ArraySize(tokens))
      return AZFail(error,"unsupported_identity","missing token or nesting exceeds32");
   string kind=tokens[index].kind,value=tokens[index].value; index++;
   if(kind=="null") { if(value!="") return AZFail(error,"unsupported_identity","null payload"); text="None"; return true; }
   if(kind=="bool") { if(value!="True" && value!="False") return AZFail(error,"unsupported_identity","boolean spelling"); text=value; return true; }
   if(kind=="int") { if(!AZIntegerLexeme(value)) return AZFail(error,"unsupported_identity","integer spelling"); text=value; return true; }
   if(kind=="float")
   {
      if(!AZPythonFloat(StringToDouble(value),text,error) || text!=value)
         return AZFail(error,"unsupported_float","noncanonical or unsupported float representation");
      return true;
   }
   if(kind=="str")
   { if(nested) return AZPythonString(value,text,error); text=value; return true; }
   if(kind=="datetime") return AZPythonDatetime(value,nested,text,error);
   if(kind!="tuple" && kind!="dict" && kind!="rule")
      return AZFail(error,"unsupported_identity","undeclared token kind: "+kind);
   string fields[]; int field_count=0;
   if(kind=="rule")
   {
      string declared=AZRuleFields(value);
      if(declared=="") return AZFail(error,"unsupported_identity","undeclared rule class");
      field_count=StringSplit(declared,'|',fields); text=value+"(";
   }
   else text=(kind=="tuple" ? "(" : "{");
   int count=0;
   while(index<ArraySize(tokens) && tokens[index].kind!="end")
   {
      if(count>0) text+=", ";
      string item;
      if(kind=="rule")
      {
         if(count>=field_count) return AZFail(error,"unsupported_identity","too many rule fields");
         string pair[]; StringSplit(fields[count],':',pair);
         if(tokens[index].kind!="field" || tokens[index].value!=pair[0])
            return AZFail(error,"unsupported_identity","rule field order mismatch");
         index++;
         if(index>=ArraySize(tokens) || tokens[index].kind!=pair[1])
            return AZFail(error,"unsupported_identity","rule field type mismatch");
         text+=pair[0]+"=";
      }
      if(!AZReadPython(tokens,index,true,depth+1,item,error)) return false;
      text+=item;
      if(kind=="dict")
      {
         text+=": ";
         if(!AZReadPython(tokens,index,true,depth+1,item,error)) return false;
         text+=item;
      }
      count++;
   }
   if(index>=ArraySize(tokens) || tokens[index].value!="" ||
      (kind=="rule" && count!=field_count))
      return AZFail(error,"unsupported_identity","unterminated or incomplete composite");
   index++;
   if(kind=="tuple" && count==1) text+=",";
   text+=(kind=="dict" ? "}" : ")"); return true;
}
bool AZPythonPart(const AZIdentityPart &part,string &text,AZError &error)
{
   error.code=""; error.message=""; int index=0;
   if(!AZReadPython(part.tokens,index,false,0,text,error) || index!=ArraySize(part.tokens))
   { text=""; if(error.code=="") AZFail(error,"unsupported_identity","trailing tokens"); return false; }
   return true;
}
bool AZStableId(const AZIdentityPart &parts[],string &id,AZError &error)
{
   id=""; string joined="",value;
   // No frozen AZ03 call has zero parts. CryptEncode rejects empty input;
   // keep this unsupported boundary explicit rather than manufacturing a digest.
   if(ArraySize(parts)==0) return AZFail(error,"unsupported_identity","at least one identity part required");
   for(int i=0;i<ArraySize(parts);i++)
   {
      if(!AZPythonPart(parts[i],value,error)) return false;
      if(i>0) joined+="|";
      joined+=value;
   }
   uchar data[],key[],digest[];
   int size=StringToCharArray(joined,data,0,WHOLE_ARRAY,CP_UTF8);
   if(size<1) return AZFail(error,"identity_encoding","UTF8 conversion failed");
   ArrayResize(data,size-1);
   if(CryptEncode(CRYPT_HASH_SHA256,data,key,digest)!=32)
      return AZFail(error,"identity_hash","SHA256 failed");
   for(int i=0;i<12;i++) id+=StringFormat("%02x",(int)digest[i]);
   error.code=""; error.message=""; return true;
}
#endif
