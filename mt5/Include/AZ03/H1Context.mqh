#ifndef AZ03_H1_CONTEXT_MQH
#define AZ03_H1_CONTEXT_MQH
#include "Types.mqh"
#include "Identity.mqh"
#include "Clock.mqh"
#include "ObservedCalendar.mqh"
#include "Trend.mqh"
// Decimal prices are parsed from Python-compatible shortest float lexemes. All
// decision arithmetic is checked int64 with a common adaptive decimal scale.
// ATR remains sum/14; body >= .5 ATR compares to sum/28 without division rounding.
// At most19 significant integer digits plus /28 cannot put a finite price
// lattice boundary within Decimal28 rounding error; exact equality terminates.
// Unsupported magnitude/precision fails explicitly, never falls back to doubles.
bool AZH1Decimal(const double price,long &units,int &places,AZError &error)
{
   string text;
   if(price<=0 || !AZPythonFloat(price,text,error))
      return AZFail(error,"h1_decimal_range","finite positive decimal price required");
   int at=StringFind(text,"e"),exponent=0;
   if(at>=0) { exponent=(int)StringToInteger(StringSubstr(text,at+1)); text=StringSubstr(text,0,at); }
   at=StringFind(text,"."); places=(at<0 ? 0 : StringLen(text)-at-1)-exponent;
   StringReplace(text,".","");
   while(StringLen(text)>1 && StringSubstr(text,0,1)=="0") text=StringSubstr(text,1);
   if(places<0) { for(int i=0;i< -places;i++) text+="0"; places=0; }
   // Canonical float str has .0 for integral values; retain its Decimal exponent.
   if(places>17 || StringLen(text)>19 || (StringLen(text)==19 && text>"9223372036854775807"))
      return AZFail(error,"h1_decimal_range","price precision/magnitude exceeds checked lineage");
   units=StringToInteger(text);
   return units>0 ? true : AZFail(error,"h1_decimal_range","decimal conversion overflow");
}
bool AZH1Scale(const long value,const int from,const int to,long &out,AZError &error)
{
   out=value;
   if(from<0 || to<from || to>17 || value<0)
      return AZFail(error,"h1_decimal_range","invalid decimal scale");
   for(int i=from;i<to;i++)
   { if(out>LONG_MAX/10) return AZFail(error,"h1_decimal_range","decimal rescale overflow"); out*=10; }
   return true;
}
bool AZH1Units(const double value,const int places,long &out,AZError &error)
{
   long units; int source;
   return AZH1Decimal(value,units,source,error) && AZH1Scale(units,source,places,out,error);
}
string AZH1ISO(const long stamp)
{
   string text; AZError error; AZUTCText(stamp,text,error);
   return StringSubstr(text,0,19)+"+00:00";
}
long AZH1Epoch(const string text)
{
   string native=StringSubstr(text,0,19); StringReplace(native,"-","."); StringReplace(native,"T"," ");
   return (long)StringToTime(native);
}
bool AZH1SecondUTC(const string text)
{
   int n=StringLen(text);
   if((n!=20 && n!=25) || !AZUTCValid(text)) return false;
   string normalized=n==20 ? StringSubstr(text,0,19)+"+00:00" : text;
   return AZH1ISO(AZH1Epoch(text))==normalized;
}
bool AZH1BarValid(const AZBar &b,const string symbol)
{
   return b.id!="" && b.timeframe=="H1" && b.envelope.binding.symbol==symbol &&
      b.envelope.time_basis=="utc" && b.server_close-b.server_open==3600 &&
      AZClockEpoch(b.server_open) && AZClockEpoch(b.server_close) &&
      b.utc_open.present && b.utc_close.present && AZH1SecondUTC(b.utc_open.value) && AZH1SecondUTC(b.utc_close.value) &&
      AZH1Epoch(b.utc_close.value)-AZH1Epoch(b.utc_open.value)==3600 &&
      MathIsValidNumber(b.open) && b.open>0 && MathIsValidNumber(b.high) && b.high>0 &&
      MathIsValidNumber(b.low) && b.low>0 && MathIsValidNumber(b.close) && b.close>0 &&
      b.high>=MathMax(b.open,MathMax(b.close,b.low)) && b.low<=MathMin(b.open,MathMin(b.close,b.high)) &&
      MathIsValidNumber(b.volume) && b.volume>=0 &&
      (!b.spread.present || (MathIsValidNumber(b.spread.value) && b.spread.value>=0));
}
// Format Decimal(sum /14), precision28 ROUND_HALF_EVEN, preserving inherited
// range exponents for terminating division. No binary ATR value enters a gate.
string AZH1ATRText(long numerator,const int scale,const int inherited)
{
   for(int i=inherited;i<scale;i++) numerator/=10;
   long quotient=numerator/14,remainder=numerator%14;
   string digits=IntegerToString(quotient); int fractional=0;
   int significant=(quotient==0 ? 0 : StringLen(digits));
   while(remainder!=0 && significant<28)
   {
      remainder*=10; int digit=(int)(remainder/14); remainder%=14;
      digits+=IntegerToString(digit); fractional++;
      if(significant>0 || digit!=0) significant++;
   }
   int places=inherited+fractional;
   if(remainder*2>14 || (remainder*2==14 && (StringGetCharacter(digits,StringLen(digits)-1)-'0')%2==1))
   {
      int i=StringLen(digits)-1;
      while(i>=0 && StringGetCharacter(digits,i)=='9') { StringSetCharacter(digits,i,'0'); i--; }
      if(i>=0) StringSetCharacter(digits,i,(ushort)(StringGetCharacter(digits,i)+1));
      else { digits="1"+digits; if(significant==28) { digits=StringSubstr(digits,0,StringLen(digits)-1); places--; } }
   }
   while(StringLen(digits)>1 && StringSubstr(digits,0,1)=="0") digits=StringSubstr(digits,1);
   int adjusted=StringLen(digits)-places-1;
   if(adjusted< -6)
      return StringSubstr(digits,0,1)+(StringLen(digits)>1 ? "."+StringSubstr(digits,1) : "")+
         "E-"+IntegerToString(-adjusted);
   if(places==0) return digits;
   while(StringLen(digits)<=places) digits="0"+digits;
   return StringSubstr(digits,0,StringLen(digits)-places)+"."+
      StringSubstr(digits,StringLen(digits)-places);
}
bool AZH1ZoneId(const string direction,const long clock,string &id,AZError &error)
{
   AZIdentityPart parts[]; ArrayResize(parts,4);
   ArrayResize(parts[0].tokens,1); parts[0].tokens[0].kind="str";
   parts[0].tokens[0].value="h1-fvg-delivery-zone-v1";
   ArrayResize(parts[1].tokens,1); parts[1].tokens[0].kind="str"; parts[1].tokens[0].value=direction;
   ArrayResize(parts[2].tokens,1); parts[2].tokens[0].kind="datetime"; parts[2].tokens[0].value=AZH1ISO(clock);
   ArrayResize(parts[3].tokens,4); parts[3].tokens[0].kind="rule"; parts[3].tokens[0].value="DeliveryRule";
   parts[3].tokens[1].kind="field"; parts[3].tokens[1].value="activation";
   parts[3].tokens[2].kind="str"; parts[3].tokens[2].value="respected";
   parts[3].tokens[3].kind="end"; parts[3].tokens[3].value="";
   return AZStableId(parts,id,error);
}
class CAZH1
{
private:
   AZH1Checkpoint m_state;
   bool Rescale(const AZBar &bar,AZError &error)
   {
      double prices[]={bar.open,bar.high,bar.low,bar.close,m_state.tick_size};
      int scale=m_state.decimal_places;
      for(int i=0;i<5;i++) { long value; int places;
         if(!AZH1Decimal(prices[i],value,places,error)) return false; scale=MathMax(scale,places); }
      long converted;
      // Check every price, including retained previous closes, at the new scale.
      for(int i=0;i<5;i++) if(!AZH1Units(prices[i],scale,converted,error)) return false;
      for(int i=0;i<ArraySize(m_state.previous);i++)
      {
         double old[]={m_state.previous[i].open,m_state.previous[i].high,
            m_state.previous[i].low,m_state.previous[i].close};
         for(int j=0;j<4;j++) if(!AZH1Units(old[j],scale,converted,error)) return false;
      }
      for(int i=0;i<ArraySize(m_state.ranges);i++)
      { if(!AZH1Scale(m_state.ranges[i],m_state.decimal_places,scale,converted,error)) return false;
         m_state.ranges[i]=converted; }
      if(!AZH1Scale(m_state.prior_atr_sum,m_state.decimal_places,scale,converted,error)) return false;
      m_state.prior_atr_sum=converted; m_state.decimal_places=scale;
      return true;
   }
   void Record(AZDecision &ds[],const AZBar &bar,const string stage,const bool allowed,
               const string reason,const AZH1Evidence &evidence)
   {
      int i=ArraySize(ds); ArrayResize(ds,i+1); ds[i].stage=stage; ds[i].reason=reason;
      ds[i].allowed=allowed; ds[i].envelope.time_basis="utc";
      ds[i].envelope.utc.present=true; ds[i].envelope.utc.value=bar.utc_close.value; ds[i].h1=evidence;
   }
   string Invalid(const AZH1Zone &zone,const AZBar &bar,const bool awaiting,AZError &error)
   {
      long age=AZH1Epoch(bar.utc_close.value)-zone.formation_known_at;
      if(age>86400) return "formation_age_expired";
      long close,far;
      if(!AZH1Units(bar.close,m_state.decimal_places,close,error) ||
         !AZH1Units(zone.far_edge,m_state.decimal_places,far,error)) return "arithmetic_error";
      if((zone.direction=="long" && close<far) || (zone.direction=="short" && close>far))
         return "protected_fvg_far_close_broken";
      if(awaiting && age>43200) return "first_respect_deadline_expired";
      return "";
   }
   bool Advance(AZBar &bar,AZDecision &ds[],AZError &error)
   {
      int prior_count=ArraySize(m_state.previous); long clock=AZH1Epoch(bar.utc_close.value);
      double previous=prior_count>0 ? m_state.previous[prior_count-1].close : bar.open;
      AZH1Closure closure;
      if(prior_count>0 && AZH1Epoch(m_state.previous[prior_count-1].utc_close.value)!=AZH1Epoch(bar.utc_open.value))
      {
         closure.present=true; closure.start=AZH1Epoch(m_state.previous[prior_count-1].utc_close.value);
         closure.end=AZH1Epoch(bar.utc_open.value); closure.known_at=clock;
         CAZObservedCalendar calendar;
         if(!calendar.Observe(m_state.closures,closure.start,closure.end,closure.recognized,error)) return false;
         m_state.context.pending.present=false; m_state.segment_hours=0;
         if(!closure.recognized) { m_state.context.active.present=false;
            ArrayResize(m_state.ranges,0); ArrayResize(m_state.range_places,0);
            m_state.atr_observed_hours=0; previous=bar.open; }
         AZH1Evidence e; e.closure=closure;
         Record(ds,bar,"closure",closure.recognized,closure.recognized ?
            "recognized_recurring_closure" : "unknown_closure_reset",e);
      }
      bool current_atr_ready=ArraySize(m_state.ranges)==14; long current_sum=0; int current_places=0;
      for(int i=0;i<ArraySize(m_state.ranges);i++)
      { if(current_sum>LONG_MAX-m_state.ranges[i]) return AZFail(error,"h1_decimal_range","ATR sum overflow");
         current_sum+=m_state.ranges[i]; current_places=MathMax(current_places,m_state.range_places[i]); }
      long hi,lo,prev; int hp,lp,pp; long unused;
      if(!AZH1Units(bar.high,m_state.decimal_places,hi,error) || !AZH1Units(bar.low,m_state.decimal_places,lo,error) ||
         !AZH1Units(previous,m_state.decimal_places,prev,error) ||
         !AZH1Decimal(bar.high,unused,hp,error) || !AZH1Decimal(bar.low,unused,lp,error) ||
         !AZH1Decimal(previous,unused,pp,error)) return false;
      long tr=hi-lo,high_prior=(hi>=prev ? hi-prev : prev-hi),low_prior=(lo>=prev ? lo-prev : prev-lo);
      int tr_places=MathMax(hp,lp);
      if(high_prior>tr) { tr=high_prior; tr_places=MathMax(hp,pp); }
      if(low_prior>tr) { tr=low_prior; tr_places=MathMax(lp,pp); }
      int ranges=ArraySize(m_state.ranges);
      if(ranges==14) { for(int i=1;i<14;i++) { m_state.ranges[i-1]=m_state.ranges[i];
         m_state.range_places[i-1]=m_state.range_places[i]; } ranges=13; }
      ArrayResize(m_state.ranges,ranges+1); ArrayResize(m_state.range_places,ranges+1);
      m_state.ranges[ranges]=tr; m_state.range_places[ranges]=tr_places;
      if(m_state.context.active.present)
      {
         string reason=Invalid(m_state.context.active,bar,false,error);
         if(error.code!="") return false;
         if(reason!="") { AZH1Evidence e; e.active=m_state.context.active; e.pending=m_state.context.pending;
            Record(ds,bar,"invalidation",false,reason,e); m_state.context.active.present=false;
            m_state.context.pending.present=false; }
      }
      if(m_state.context.pending.present)
      {
         string reason=Invalid(m_state.context.pending,bar,true,error);
         if(error.code!="") return false;
         if(reason!="") { AZH1Evidence e; e.pending=m_state.context.pending;
            Record(ds,bar,"pending_invalidation",false,reason,e); m_state.context.pending.present=false; }
         else
         {
            int sign=m_state.context.pending.direction=="long" ? 1 : -1;
            long adverse,near,close,open,tick;
            if(!AZH1Units(sign==1 ? bar.low : bar.high,m_state.decimal_places,adverse,error) ||
               !AZH1Units(m_state.context.pending.near_edge,m_state.decimal_places,near,error) ||
               !AZH1Units(bar.close,m_state.decimal_places,close,error) ||
               !AZH1Units(bar.open,m_state.decimal_places,open,error) ||
               !AZH1Units(m_state.tick_size,m_state.decimal_places,tick,error)) return false;
            if((sign==1 && adverse<=near) || (sign==-1 && adverse>=near))
            {
               bool allowed=(sign==1 ? close>open && close-near>=tick : close<open && near-close>=tick);
               AZH1Evidence e; e.pending=m_state.context.pending; e.previous_active=m_state.context.active; e.touch=bar;
               Record(ds,bar,"first_touch",allowed,allowed ? "first_touch_respected" : "first_touch_failed_respect",e);
               if(allowed) { m_state.context.active=m_state.context.pending;
                  m_state.context.active.respected=true; m_state.context.active.respect_known_at=clock;
                  m_state.context.active.respect_bar=bar; }
               m_state.context.pending.present=false;
            }
         }
      }
      AZH1Zone candidates[];
      if(m_state.segment_hours>=2)
      {
         AZBar older=m_state.previous[0],middle=m_state.previous[1]; long tick;
         if(!AZH1Units(m_state.tick_size,m_state.decimal_places,tick,error)) return false;
         for(int direction=0;direction<2;direction++)
         {
            double low=direction==0 ? older.high : bar.high,high=direction==0 ? bar.low : older.low;
            long lower,upper,open,close;
            if(!AZH1Units(low,m_state.decimal_places,lower,error) || !AZH1Units(high,m_state.decimal_places,upper,error) ||
               !AZH1Units(middle.open,m_state.decimal_places,open,error) ||
               !AZH1Units(middle.close,m_state.decimal_places,close,error)) return false;
            if(upper-lower<tick) continue;
            long body=direction==0 ? close-open : open-close;
            long threshold=m_state.prior_atr_sum/28+(m_state.prior_atr_sum%28>0 ? 1 : 0);
            bool allowed=m_state.prior_atr_ready && body>0 && body>=threshold;
            AZH1Zone zone; zone.present=true; zone.direction=direction==0 ? "long" : "short";
            zone.low=low; zone.high=high; zone.far_edge=direction==0 ? low : high;
            zone.near_edge=direction==0 ? high : low; zone.formation_known_at=clock;
            zone.middle_atr_sum=m_state.prior_atr_sum; zone.middle_atr_scale=m_state.decimal_places;
            zone.middle_atr_places=m_state.prior_atr_places;
            if(m_state.prior_atr_ready) zone.middle_prior_atr_exact=AZH1ATRText(
               zone.middle_atr_sum,zone.middle_atr_scale,zone.middle_atr_places);
            zone.formation_bars[0]=older; zone.formation_bars[1]=middle; zone.formation_bars[2]=bar;
            if(!AZH1ZoneId(zone.direction,clock,zone.id,error)) return false;
            AZH1Evidence e; e.formation=zone;
            Record(ds,bar,"formation",allowed,allowed ? "completed_h1_fvg_qualified" :
               !m_state.prior_atr_ready ? "atr_warmup" : "weak_fvg_middle_body",e);
            if(allowed) { int n=ArraySize(candidates); ArrayResize(candidates,n+1); candidates[n]=zone; }
         }
      }
      if(ArraySize(candidates)>1)
      { AZH1Evidence e; Record(ds,bar,"context",false,"ambiguous_h1_fvg_formations",e);
         m_state.context.active.present=false; m_state.context.pending.present=false; }
      else if(ArraySize(candidates)==1)
      {
         AZH1Zone newest=candidates[0];
         if(m_state.context.active.present && newest.direction!=m_state.context.active.direction)
         { AZH1Evidence e; e.active=m_state.context.active;
            Record(ds,bar,"invalidation",false,"opposite_qualified_fvg",e); m_state.context.active.present=false; }
         else if(m_state.context.active.present)
         { AZH1Evidence e; e.active=m_state.context.active; e.newest=newest;
            Record(ds,bar,"continuity",true,"keep_respected_protection_pending_same_direction",e); }
         if(m_state.context.pending.present)
         { AZH1Evidence e; e.pending=m_state.context.pending;
            Record(ds,bar,"pending_superseded",false,"newest_pending_fvg_supersedes",e); }
         m_state.context.pending=newest;
      }
      m_state.context.observed_at=clock; m_state.context.closure=closure;
      m_state.context.direction=m_state.context.active.present ? m_state.context.active.direction : "";
      if(!AZTrendStep(bar,m_state.context,error)) return false;
      m_state.prior_atr_sum=current_sum; m_state.prior_atr_places=current_places;
      m_state.prior_atr_ready=current_atr_ready; m_state.segment_hours++;
      m_state.atr_observed_hours=MathMin(15,m_state.atr_observed_hours+1);
      if(prior_count<2) { ArrayResize(m_state.previous,prior_count+1); m_state.previous[prior_count]=bar; }
      else { m_state.previous[0]=m_state.previous[1]; m_state.previous[1]=bar; }
      return true;
   }
   bool ZoneValid(const AZH1Zone &z,const AZH1Checkpoint &state,AZError &error)
   {
      if(!z.present) return true;
      if(z.direction!="long" && z.direction!="short") return false;
      if(!MathIsValidNumber(z.low) || !MathIsValidNumber(z.high) || z.low<=0 || z.high<=z.low ||
         z.far_edge!=(z.direction=="long" ? z.low : z.high) ||
         z.near_edge!=(z.direction=="long" ? z.high : z.low) ||
         z.formation_known_at>state.context.observed_at || z.middle_atr_sum<0 ||
         z.middle_atr_scale<0 || z.middle_atr_scale>17 || z.middle_atr_places<0 ||
         z.middle_atr_places>z.middle_atr_scale || z.middle_prior_atr_exact!=
         AZH1ATRText(z.middle_atr_sum,z.middle_atr_scale,z.middle_atr_places)) return false;
      string id; if(!AZH1ZoneId(z.direction,z.formation_known_at,id,error) || id!=z.id) return false;
      for(int i=0;i<3;i++) if(!AZH1BarValid(z.formation_bars[i],state.symbol) ||
         (i>0 && AZH1Epoch(z.formation_bars[i-1].utc_close.value)!=AZH1Epoch(z.formation_bars[i].utc_open.value))) return false;
      if(AZH1Epoch(z.formation_bars[2].utc_close.value)!=z.formation_known_at) return false;
      if(z.respected && (!AZH1BarValid(z.respect_bar,state.symbol) ||
         AZH1Epoch(z.respect_bar.utc_close.value)!=z.respect_known_at ||
         z.respect_known_at<=z.formation_known_at || z.respect_known_at>state.context.observed_at)) return false;
      return true;
   }
public:
   bool Configure(const string symbol,const double tick,AZError &error)
   {
      error.code=""; error.message=""; long units; int places;
      if(symbol=="" || !AZH1Decimal(tick,units,places,error))
         return AZFail(error,"h1_configuration","symbol and supported positive tick required");
      AZH1Checkpoint clean; clean.symbol=symbol; clean.tick_size=tick; clean.configured=true;
      m_state=clean; return true;
   }
   bool Step(const AZBar &observation,AZDecision &decisions[],AZError &error)
   {
      error.code=""; error.message=""; ArrayResize(decisions,0);
      if(!m_state.configured) return AZFail(error,"h1_configuration","configure or restore before Step");
      if(!AZH1BarValid(observation,m_state.symbol)) return AZFail(error,"h1_input","valid mapped closed H1 observation required");
      AZBar bar=observation; bar.utc_open.value=AZH1ISO(AZH1Epoch(observation.utc_open.value));
      bar.utc_close.value=AZH1ISO(AZH1Epoch(observation.utc_close.value));
      int n=ArraySize(m_state.previous);
      if(n>0 && (AZH1Epoch(bar.utc_open.value)<m_state.context.observed_at ||
         bar.server_open<m_state.previous[n-1].server_close))
         return AZFail(error,"h1_order","H1 observations must be ordered and nonoverlapping");
      if(m_state.segment_hours==INT_MAX) return AZFail(error,"h1_range","segment counter overflow");
      AZH1Checkpoint before=m_state;
      if(!Rescale(bar,error) || !Advance(bar,decisions,error))
      { m_state=before; ArrayResize(decisions,0); return false; }
      return true;
   }
   bool Context(AZH1Context &out) { out=m_state.context; return m_state.context.observed_hours>0; }
   bool ContextAt(const long consumer_m5_close,AZH1Context &out,AZError &error)
   {
      error.code=""; error.message="";
      if(m_state.context.observed_hours==0 || m_state.context.observed_at>consumer_m5_close)
         return AZFail(error,"h1_unavailable","no H1 context closed at consumer clock");
      out=m_state.context; return true;
   }
   bool Save(AZState &state,AZError &error)
   { error.code=""; error.message=""; if(!m_state.configured) return AZFail(error,"h1_configuration","unconfigured H1 state");
      state.h1=m_state; return true; }
   bool Restore(AZState &state,AZError &error)
   {
      error.code=""; error.message=""; AZH1Checkpoint s=state.h1; long units; int places;
      if(!s.configured || s.symbol=="" || !AZH1Decimal(s.tick_size,units,places,error) ||
         (m_state.configured && (m_state.symbol!=s.symbol || m_state.tick_size!=s.tick_size)) ||
         s.decimal_places<0 || s.decimal_places>17 || s.segment_hours<0 ||
         s.context.observed_hours<0 || s.segment_hours>s.context.observed_hours ||
         ArraySize(s.ranges)>14 || ArraySize(s.range_places)!=ArraySize(s.ranges) ||
         ArraySize(s.previous)!=(s.context.observed_hours>1 ? 2 : (int)s.context.observed_hours) ||
         s.atr_observed_hours<0 || s.atr_observed_hours>15 ||
         s.prior_atr_ready!=(s.atr_observed_hours==15) ||
         ArraySize(s.ranges)!=MathMin(14,s.atr_observed_hours) ||
         s.atr_observed_hours>s.context.observed_hours ||
         s.prior_atr_sum<0 || s.prior_atr_places<0 || s.prior_atr_places>s.decimal_places ||
         !MathIsValidNumber(s.context.ema20) || !MathIsValidNumber(s.context.ema50))
         return AZFail(error,"h1_checkpoint","invalid H1 configuration, bounds or lineage");
      long sum=0;
      for(int i=0;i<ArraySize(s.ranges);i++)
      {
         if(s.ranges[i]<0 || s.range_places[i]<0 || s.range_places[i]>s.decimal_places ||
            sum>LONG_MAX-s.ranges[i]) return AZFail(error,"h1_checkpoint","invalid ATR range lineage");
         sum+=s.ranges[i];
      }
      for(int i=0;i<ArraySize(s.previous);i++)
         if(!AZH1BarValid(s.previous[i],s.symbol) || (i>0 &&
            AZH1Epoch(s.previous[i].utc_open.value)<AZH1Epoch(s.previous[i-1].utc_close.value)))
            return AZFail(error,"h1_checkpoint","invalid retained closed observations");
      if(s.context.observed_hours>0 && (s.context.ema20<=0 || s.context.ema50<=0 ||
         AZH1Epoch(s.previous[ArraySize(s.previous)-1].utc_close.value)!=s.context.observed_at))
         return AZFail(error,"h1_checkpoint","invalid observed clock/EMA");
      for(int i=0;i<ArraySize(s.closures);i++)
      {
         if(s.closures[i].signature=="" || s.closures[i].count<=0)
            return AZFail(error,"h1_checkpoint","invalid closure count");
         for(int j=0;j<i;j++) if(s.closures[i].signature==s.closures[j].signature)
            return AZFail(error,"h1_checkpoint","duplicate closure signature");
      }
      if(!ZoneValid(s.context.active,s,error) || !ZoneValid(s.context.pending,s,error) ||
         (s.context.active.present && !s.context.active.respected) ||
         (s.context.pending.present && s.context.pending.respected) ||
         s.context.direction!=(s.context.active.present ? s.context.active.direction : ""))
         return AZFail(error,"h1_checkpoint","invalid H1 zone lineage");
      m_state=s; return true;
   }
};
#endif
