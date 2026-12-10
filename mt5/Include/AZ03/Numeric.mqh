#ifndef AZ03_NUMERIC_MQH
#define AZ03_NUMERIC_MQH
#include "Types.mqh"
#include "Identity.mqh"
// Decimal coefficient/scale arithmetic uses checked signed64. No epsilon.
struct AZDecimal { long coefficient; int scale; };
bool AZMultiply10(long &number,AZError &error)
{
   if(number>LONG_MAX/10 || number< -LONG_MAX/10)
      return AZFail(error,"numeric_overflow","decimal coefficient overflow");
   number*=10; return true;
}
bool AZDecimalParse(const string value,AZDecimal &out,AZError &error)
{
   out.coefficient=0; out.scale=0;
   int n=StringLen(value),i=0,exponent=0;
   bool negative=false,dot=false,digit=false;
   if(n==0) return AZFail(error,"invalid_decimal","empty decimal");
   if(StringSubstr(value,0,1)=="-") { negative=true; i++; }
   for(;i<n;i++)
   {
      ushort c=StringGetCharacter(value,i);
      if(c=='e' || c=='E')
      {
         string exp=StringSubstr(value,i+1);
         int start=0;
         if(StringSubstr(exp,0,1)=="+" || StringSubstr(exp,0,1)=="-") start=1;
         if(StringLen(exp)<=start || StringLen(exp)>4)
            return AZFail(error,"numeric_overflow","decimal exponent overflow");
         for(int j=start;j<StringLen(exp);j++)
            if(StringGetCharacter(exp,j)<'0' || StringGetCharacter(exp,j)>'9')
               return AZFail(error,"invalid_decimal","exponent digits required");
         exponent=(int)StringToInteger(exp); i=n; break;
      }
      if(c=='.' && !dot) { dot=true; continue; }
      if(c<'0' || c>'9') return AZFail(error,"invalid_decimal","decimal digits required");
      if(!AZMultiply10(out.coefficient,error) || out.coefficient>LONG_MAX-(c-'0'))
         return AZFail(error,"numeric_overflow","decimal coefficient overflow");
      out.coefficient+=c-'0'; digit=true;
      if(dot) out.scale++;
   }
   if(!digit) return AZFail(error,"invalid_decimal","missing coefficient");
   out.scale-=exponent;
   if(negative) out.coefficient= -out.coefficient;
   while(out.scale>0 && out.coefficient%10==0)
   { out.coefficient/=10; out.scale--; }
   while(out.scale<0)
   { if(!AZMultiply10(out.coefficient,error)) return false; out.scale++; }
   if(out.scale>18) return AZFail(error,"numeric_overflow","decimal scale exceeds18");
   return true;
}
bool AZDecimalFromDouble(const double value,AZDecimal &out,AZError &error)
{
   string text;
   if(!AZPythonFloat(value,text,error)) return false;
   return AZDecimalParse(text,out,error);
}
bool AZDecimalAlign(AZDecimal &a,AZDecimal &b,AZError &error)
{
   while(a.scale<b.scale) { if(!AZMultiply10(a.coefficient,error)) return false; a.scale++; }
   while(b.scale<a.scale) { if(!AZMultiply10(b.coefficient,error)) return false; b.scale++; }
   return true;
}
bool AZBeyondChecked(double quote,double level,double tick,int sign,bool &result,AZError &error)
{
   result=false; error.code=""; error.message="";
   if(sign!=1 && sign!=-1) return AZFail(error,"invalid_sign","direction must be1 or-1");
   AZDecimal q,l,t;
   if(!AZDecimalFromDouble(quote,q,error) || !AZDecimalFromDouble(level,l,error) ||
      !AZDecimalFromDouble(tick,t,error)) return false;
   if(t.coefficient<=0) return AZFail(error,"invalid_tick","positive tick required");
   if(!AZDecimalAlign(q,l,error) || !AZDecimalAlign(q,t,error) || !AZDecimalAlign(q,l,error)) return false;
   if((l.coefficient<0 && q.coefficient>LONG_MAX+l.coefficient) ||
      (l.coefficient>0 && q.coefficient< -LONG_MAX+l.coefficient))
      return AZFail(error,"numeric_overflow","decimal subtraction overflow");
   long delta=q.coefficient-l.coefficient;
   result=(sign==1 ? delta>=t.coefficient : delta<= -t.coefficient);
   return true;
}
bool AZOutwardChecked(double price,double tick,bool up,double &result,AZError &error)
{
   result=EMPTY_VALUE; error.code=""; error.message="";
   AZDecimal p,t;
   if(!AZDecimalFromDouble(price,p,error) || !AZDecimalFromDouble(tick,t,error)) return false;
   if(t.coefficient<=0) return AZFail(error,"invalid_tick","positive tick required");
   if(!AZDecimalAlign(p,t,error)) return false;
   long count=p.coefficient/t.coefficient,remainder=p.coefficient%t.coefficient;
   if(remainder!=0)
   {
      if(up && p.coefficient>0) count++;
      if(!up && p.coefficient<0) count--;
   }
   if(count>LONG_MAX/t.coefficient || count< -LONG_MAX/t.coefficient)
      return AZFail(error,"numeric_overflow","rounded coefficient overflow");
   long coefficient=count*t.coefficient;
   string text=IntegerToString(coefficient);
   bool negative=coefficient<0;
   if(negative) text=StringSubstr(text,1);
   while(StringLen(text)<=p.scale) text="0"+text;
   if(p.scale>0) text=StringSubstr(text,0,StringLen(text)-p.scale)+"."+
      StringSubstr(text,StringLen(text)-p.scale);
   if(negative) text="-"+text;
   result=StringToDouble(text);
   if(!MathIsValidNumber(result) || result==EMPTY_VALUE)
      return AZFail(error,"numeric_overflow","rounded double overflow");
   return true;
}
// Compatibility wrappers: EMPTY_VALUE means failure, never a supported price.
// Consumers requiring failure detail must use the checked primary interfaces.
double AZOutward(double price,double tick,bool up)
{ double result; AZError error; if(!AZOutwardChecked(price,tick,up,result,error)) return EMPTY_VALUE; return result; }
bool AZBeyond(double quote,double level,double tick,int sign)
{ bool result; AZError error; return AZBeyondChecked(quote,level,tick,sign,result,error) && result; }
#endif
