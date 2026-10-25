#ifndef AZ03_TREND_MQH
#define AZ03_TREND_MQH
#include "Types.mqh"
// Python floating seeding and operation order. Gaps never reset observed-hour EMA.
bool AZTrendStep(const AZBar &bar,AZH1Context &context,AZError &error)
{
   if(context.observed_hours==LONG_MAX)
      return AZFail(error,"h1_trend_range","observed-hour counter overflow");
   double previous=context.ema20;
   if(context.observed_hours==0) { context.ema20=bar.close; context.ema50=bar.close; }
   else
   {
      context.ema20=context.ema20+2.0/21.0*(bar.close-context.ema20);
      context.ema50=context.ema50+2.0/51.0*(bar.close-context.ema50);
   }
   context.observed_hours++; context.dual_direction=""; context.slope_direction="";
   if(context.observed_hours>=100)
   {
      if(bar.close>context.ema20 && context.ema20>previous)
      { context.slope_direction="long"; if(context.ema20>context.ema50) context.dual_direction="long"; }
      else if(bar.close<context.ema20 && context.ema20<previous)
      { context.slope_direction="short"; if(context.ema20<context.ema50) context.dual_direction="short"; }
   }
   return MathIsValidNumber(context.ema20) && MathIsValidNumber(context.ema50) ? true :
      AZFail(error,"h1_trend_range","nonfinite EMA result");
}
#endif
