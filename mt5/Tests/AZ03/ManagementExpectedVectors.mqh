// Frozen be_stop reference outputs; fixture only.
#ifndef AZ03_MANAGEMENT_EXPECTED_VECTORS_MQH
#define AZ03_MANAGEMENT_EXPECTED_VECTORS_MQH
void AZManagementPureVectors()
{
   {
      AZBar bars[]; ArrayResize(bars,7); AZPositionState p; double sl=0; bool earned=false;
      bars[0].server_open=1767669900; bars[0].server_close=1767670200;
      bars[0].open=1016.0; bars[0].high=1020.0; bars[0].low=1012.0; bars[0].close=1017.0;
      bars[1].server_open=1767670200; bars[1].server_close=1767670500;
      bars[1].open=1016.0; bars[1].high=1020.0; bars[1].low=1012.0; bars[1].close=1017.0;
      bars[2].server_open=1767670500; bars[2].server_close=1767670800;
      bars[2].open=1016.0; bars[2].high=1020.0; bars[2].low=1012.0; bars[2].close=1017.0;
      bars[3].server_open=1767670800; bars[3].server_close=1767671100;
      bars[3].open=1016.0; bars[3].high=1020.0; bars[3].low=1012.0; bars[3].close=1017.0;
      bars[4].server_open=1767671100; bars[4].server_close=1767671400;
      bars[4].open=1016.0; bars[4].high=1020.0; bars[4].low=1012.0; bars[4].close=1017.0;
      bars[5].server_open=1767671400; bars[5].server_close=1767671700;
      bars[5].open=1016.0; bars[5].high=1020.0; bars[5].low=1012.0; bars[5].close=1017.0;
      bars[6].server_open=1767671700; bars[6].server_close=1767672000;
      bars[6].open=1021.0; bars[6].high=1022.0; bars[6].low=1015.0; bars[6].close=1018.0;
      p.direction="long"; p.entry=1000.0; p.initial_stop=990.0; p.current_stop=990.0; p.original_atr=4.0;
      p.original_tick_size=0.01; p.prior_above_one=true;
      bool proposed=AZBEProposal(bars,p,0.013,1.0,sl,earned);
      AZAssert(proposed==true && earned==true && MathAbs(sl-1000.02)<1e-8,"reference_long_cost_rounding");
   }
   {
      AZBar bars[]; ArrayResize(bars,7); AZPositionState p; double sl=0; bool earned=false;
      bars[0].server_open=1767669900; bars[0].server_close=1767670200;
      bars[0].open=1016.0; bars[0].high=1020.0; bars[0].low=1012.0; bars[0].close=1017.0;
      bars[1].server_open=1767670200; bars[1].server_close=1767670500;
      bars[1].open=1016.0; bars[1].high=1020.0; bars[1].low=1012.0; bars[1].close=1017.0;
      bars[2].server_open=1767670500; bars[2].server_close=1767670800;
      bars[2].open=1016.0; bars[2].high=1020.0; bars[2].low=1012.0; bars[2].close=1017.0;
      bars[3].server_open=1767670800; bars[3].server_close=1767671100;
      bars[3].open=1016.0; bars[3].high=1020.0; bars[3].low=1012.0; bars[3].close=1017.0;
      bars[4].server_open=1767671100; bars[4].server_close=1767671400;
      bars[4].open=1016.0; bars[4].high=1020.0; bars[4].low=1012.0; bars[4].close=1017.0;
      bars[5].server_open=1767671400; bars[5].server_close=1767671700;
      bars[5].open=1016.0; bars[5].high=1020.0; bars[5].low=1012.0; bars[5].close=1017.0;
      bars[6].server_open=1767671700; bars[6].server_close=1767672000;
      bars[6].open=1021.0; bars[6].high=1022.0; bars[6].low=1015.0; bars[6].close=1018.0;
      p.direction="long"; p.entry=1000.0; p.initial_stop=990.0; p.current_stop=990.0; p.original_atr=4.0;
      p.original_tick_size=0.01; p.prior_above_one=false;
      bool proposed=AZBEProposal(bars,p,0.013,1.0,sl,earned);
      AZAssert(proposed==false && earned==true,"reference_same_bar_earned");
   }
   {
      AZBar bars[]; ArrayResize(bars,7); AZPositionState p; double sl=0; bool earned=false;
      bars[0].server_open=1767669900; bars[0].server_close=1767670200;
      bars[0].open=1016.0; bars[0].high=1020.0; bars[0].low=1012.0; bars[0].close=1017.0;
      bars[1].server_open=1767670200; bars[1].server_close=1767670500;
      bars[1].open=1016.0; bars[1].high=1020.0; bars[1].low=1012.0; bars[1].close=1017.0;
      bars[2].server_open=1767670500; bars[2].server_close=1767670800;
      bars[2].open=1016.0; bars[2].high=1020.0; bars[2].low=1012.0; bars[2].close=1017.0;
      bars[3].server_open=1767670800; bars[3].server_close=1767671100;
      bars[3].open=1016.0; bars[3].high=1020.0; bars[3].low=1012.0; bars[3].close=1017.0;
      bars[4].server_open=1767671100; bars[4].server_close=1767671400;
      bars[4].open=1016.0; bars[4].high=1020.0; bars[4].low=1012.0; bars[4].close=1017.0;
      bars[5].server_open=1767671400; bars[5].server_close=1767671700;
      bars[5].open=1016.0; bars[5].high=1020.0; bars[5].low=1012.0; bars[5].close=1017.0;
      bars[6].server_open=1767671700; bars[6].server_close=1767672000;
      bars[6].open=1021.0; bars[6].high=1022.0; bars[6].low=1015.0; bars[6].close=1010.0;
      p.direction="long"; p.entry=1000.0; p.initial_stop=990.0; p.current_stop=990.0; p.original_atr=4.0;
      p.original_tick_size=0.01; p.prior_above_one=false;
      bool proposed=AZBEProposal(bars,p,0.013,1.0,sl,earned);
      AZAssert(proposed==false && earned==false,"reference_one_r_equality");
   }
   {
      AZBar bars[]; ArrayResize(bars,7); AZPositionState p; double sl=0; bool earned=false;
      bars[0].server_open=1767669900; bars[0].server_close=1767670200;
      bars[0].open=1016.0; bars[0].high=1020.0; bars[0].low=1012.0; bars[0].close=1017.0;
      bars[1].server_open=1767670200; bars[1].server_close=1767670500;
      bars[1].open=1016.0; bars[1].high=1020.0; bars[1].low=1012.0; bars[1].close=1017.0;
      bars[2].server_open=1767670500; bars[2].server_close=1767670800;
      bars[2].open=1016.0; bars[2].high=1020.0; bars[2].low=1012.0; bars[2].close=1017.0;
      bars[3].server_open=1767670800; bars[3].server_close=1767671100;
      bars[3].open=1016.0; bars[3].high=1020.0; bars[3].low=1012.0; bars[3].close=1017.0;
      bars[4].server_open=1767671100; bars[4].server_close=1767671400;
      bars[4].open=1016.0; bars[4].high=1020.0; bars[4].low=1012.0; bars[4].close=1017.0;
      bars[5].server_open=1767671400; bars[5].server_close=1767671700;
      bars[5].open=1016.0; bars[5].high=1020.0; bars[5].low=1012.0; bars[5].close=1017.0;
      bars[6].server_open=1767671700; bars[6].server_close=1767672000;
      bars[6].open=1021.0; bars[6].high=1022.0; bars[6].low=1015.0; bars[6].close=1010.01;
      p.direction="long"; p.entry=1000.0; p.initial_stop=990.0; p.current_stop=990.0; p.original_atr=4.0;
      p.original_tick_size=0.01; p.prior_above_one=false;
      bool proposed=AZBEProposal(bars,p,0.013,1.0,sl,earned);
      AZAssert(proposed==false && earned==true,"reference_one_r_next_tick");
   }
   {
      AZBar bars[]; ArrayResize(bars,7); AZPositionState p; double sl=0; bool earned=false;
      bars[0].server_open=1767669900; bars[0].server_close=1767670200;
      bars[0].open=1016.0; bars[0].high=1020.0; bars[0].low=1012.0; bars[0].close=1017.0;
      bars[1].server_open=1767670200; bars[1].server_close=1767670500;
      bars[1].open=1016.0; bars[1].high=1020.0; bars[1].low=1012.0; bars[1].close=1017.0;
      bars[2].server_open=1767670500; bars[2].server_close=1767670800;
      bars[2].open=1016.0; bars[2].high=1020.0; bars[2].low=1012.0; bars[2].close=1017.0;
      bars[3].server_open=1767670800; bars[3].server_close=1767671100;
      bars[3].open=1016.0; bars[3].high=1020.0; bars[3].low=1012.0; bars[3].close=1017.0;
      bars[4].server_open=1767671100; bars[4].server_close=1767671400;
      bars[4].open=1016.0; bars[4].high=1020.0; bars[4].low=1012.0; bars[4].close=1017.0;
      bars[5].server_open=1767671400; bars[5].server_close=1767671700;
      bars[5].open=1016.0; bars[5].high=1020.0; bars[5].low=1012.0; bars[5].close=1017.0;
      bars[6].server_open=1767671700; bars[6].server_close=1767672000;
      bars[6].open=1021.0; bars[6].high=1020.0; bars[6].low=1015.0; bars[6].close=1018.0;
      p.direction="long"; p.entry=1000.0; p.initial_stop=990.0; p.current_stop=990.0; p.original_atr=4.0;
      p.original_tick_size=0.01; p.prior_above_one=true;
      bool proposed=AZBEProposal(bars,p,0.013,1.0,sl,earned);
      AZAssert(proposed==false && earned==true,"reference_no_sweep");
   }
   {
      AZBar bars[]; ArrayResize(bars,7); AZPositionState p; double sl=0; bool earned=false;
      bars[0].server_open=1767669900; bars[0].server_close=1767670200;
      bars[0].open=1016.0; bars[0].high=1020.0; bars[0].low=1012.0; bars[0].close=1017.0;
      bars[1].server_open=1767670200; bars[1].server_close=1767670500;
      bars[1].open=1016.0; bars[1].high=1020.0; bars[1].low=1012.0; bars[1].close=1017.0;
      bars[2].server_open=1767670500; bars[2].server_close=1767670800;
      bars[2].open=1016.0; bars[2].high=1020.0; bars[2].low=1012.0; bars[2].close=1017.0;
      bars[3].server_open=1767670800; bars[3].server_close=1767671100;
      bars[3].open=1016.0; bars[3].high=1020.0; bars[3].low=1012.0; bars[3].close=1017.0;
      bars[4].server_open=1767671100; bars[4].server_close=1767671400;
      bars[4].open=1016.0; bars[4].high=1020.0; bars[4].low=1012.0; bars[4].close=1017.0;
      bars[5].server_open=1767671400; bars[5].server_close=1767671700;
      bars[5].open=1016.0; bars[5].high=1020.0; bars[5].low=1012.0; bars[5].close=1017.0;
      bars[6].server_open=1767671700; bars[6].server_close=1767672000;
      bars[6].open=1021.0; bars[6].high=1020.009; bars[6].low=1015.0; bars[6].close=1018.0;
      p.direction="long"; p.entry=1000.0; p.initial_stop=990.0; p.current_stop=990.0; p.original_atr=4.0;
      p.original_tick_size=0.01; p.prior_above_one=true;
      bool proposed=AZBEProposal(bars,p,0.013,1.0,sl,earned);
      AZAssert(proposed==false && earned==true,"reference_less_than_tick_sweep");
   }
   {
      AZBar bars[]; ArrayResize(bars,7); AZPositionState p; double sl=0; bool earned=false;
      bars[0].server_open=1767669900; bars[0].server_close=1767670200;
      bars[0].open=1016.0; bars[0].high=1020.0; bars[0].low=1012.0; bars[0].close=1017.0;
      bars[1].server_open=1767670200; bars[1].server_close=1767670500;
      bars[1].open=1016.0; bars[1].high=1020.0; bars[1].low=1012.0; bars[1].close=1017.0;
      bars[2].server_open=1767670500; bars[2].server_close=1767670800;
      bars[2].open=1016.0; bars[2].high=1020.0; bars[2].low=1012.0; bars[2].close=1017.0;
      bars[3].server_open=1767670800; bars[3].server_close=1767671100;
      bars[3].open=1016.0; bars[3].high=1020.0; bars[3].low=1012.0; bars[3].close=1017.0;
      bars[4].server_open=1767671100; bars[4].server_close=1767671400;
      bars[4].open=1016.0; bars[4].high=1020.0; bars[4].low=1012.0; bars[4].close=1017.0;
      bars[5].server_open=1767671400; bars[5].server_close=1767671700;
      bars[5].open=1016.0; bars[5].high=1020.0; bars[5].low=1012.0; bars[5].close=1017.0;
      bars[6].server_open=1767671700; bars[6].server_close=1767672000;
      bars[6].open=1021.0; bars[6].high=1020.01; bars[6].low=1015.0; bars[6].close=1018.0;
      p.direction="long"; p.entry=1000.0; p.initial_stop=990.0; p.current_stop=990.0; p.original_atr=4.0;
      p.original_tick_size=0.01; p.prior_above_one=true;
      bool proposed=AZBEProposal(bars,p,0.013,1.0,sl,earned);
      AZAssert(proposed==true && earned==true && MathAbs(sl-1000.02)<1e-8,"reference_exact_tick_sweep");
   }
   {
      AZBar bars[]; ArrayResize(bars,7); AZPositionState p; double sl=0; bool earned=false;
      bars[0].server_open=1767669900; bars[0].server_close=1767670200;
      bars[0].open=1016.0; bars[0].high=1020.0; bars[0].low=1012.0; bars[0].close=1017.0;
      bars[1].server_open=1767670200; bars[1].server_close=1767670500;
      bars[1].open=1016.0; bars[1].high=1020.0; bars[1].low=1012.0; bars[1].close=1017.0;
      bars[2].server_open=1767670500; bars[2].server_close=1767670800;
      bars[2].open=1016.0; bars[2].high=1020.0; bars[2].low=1012.0; bars[2].close=1017.0;
      bars[3].server_open=1767670800; bars[3].server_close=1767671100;
      bars[3].open=1016.0; bars[3].high=1020.0; bars[3].low=1012.0; bars[3].close=1017.0;
      bars[4].server_open=1767671100; bars[4].server_close=1767671400;
      bars[4].open=1016.0; bars[4].high=1020.0; bars[4].low=1012.0; bars[4].close=1017.0;
      bars[5].server_open=1767671400; bars[5].server_close=1767671700;
      bars[5].open=1016.0; bars[5].high=1020.0; bars[5].low=1012.0; bars[5].close=1017.0;
      bars[6].server_open=1767671700; bars[6].server_close=1767672000;
      bars[6].open=1021.0; bars[6].high=1022.0; bars[6].low=1015.0; bars[6].close=1018.0;
      p.direction="long"; p.entry=1000.0; p.initial_stop=990.0; p.current_stop=990.0; p.original_atr=12.0;
      p.original_tick_size=0.01; p.prior_above_one=true;
      bool proposed=AZBEProposal(bars,p,0.013,1.0,sl,earned);
      AZAssert(proposed==true && earned==true && MathAbs(sl-1000.02)<1e-8,"reference_body_equal_quarter_atr");
   }
   {
      AZBar bars[]; ArrayResize(bars,7); AZPositionState p; double sl=0; bool earned=false;
      bars[0].server_open=1767669900; bars[0].server_close=1767670200;
      bars[0].open=1016.0; bars[0].high=1020.0; bars[0].low=1012.0; bars[0].close=1017.0;
      bars[1].server_open=1767670200; bars[1].server_close=1767670500;
      bars[1].open=1016.0; bars[1].high=1020.0; bars[1].low=1012.0; bars[1].close=1017.0;
      bars[2].server_open=1767670500; bars[2].server_close=1767670800;
      bars[2].open=1016.0; bars[2].high=1020.0; bars[2].low=1012.0; bars[2].close=1017.0;
      bars[3].server_open=1767670800; bars[3].server_close=1767671100;
      bars[3].open=1016.0; bars[3].high=1020.0; bars[3].low=1012.0; bars[3].close=1017.0;
      bars[4].server_open=1767671100; bars[4].server_close=1767671400;
      bars[4].open=1016.0; bars[4].high=1020.0; bars[4].low=1012.0; bars[4].close=1017.0;
      bars[5].server_open=1767671400; bars[5].server_close=1767671700;
      bars[5].open=1016.0; bars[5].high=1020.0; bars[5].low=1012.0; bars[5].close=1017.0;
      bars[6].server_open=1767671700; bars[6].server_close=1767672000;
      bars[6].open=1021.0; bars[6].high=1022.0; bars[6].low=1015.0; bars[6].close=1018.0;
      p.direction="long"; p.entry=1000.0; p.initial_stop=990.0; p.current_stop=990.0; p.original_atr=12.001;
      p.original_tick_size=0.01; p.prior_above_one=true;
      bool proposed=AZBEProposal(bars,p,0.013,1.0,sl,earned);
      AZAssert(proposed==false && earned==true,"reference_body_below_quarter_atr");
   }
   {
      AZBar bars[]; ArrayResize(bars,7); AZPositionState p; double sl=0; bool earned=false;
      bars[0].server_open=1767669900; bars[0].server_close=1767670200;
      bars[0].open=1016.0; bars[0].high=1020.0; bars[0].low=1012.0; bars[0].close=1017.0;
      bars[1].server_open=1767670200; bars[1].server_close=1767670500;
      bars[1].open=1016.0; bars[1].high=1020.0; bars[1].low=1012.0; bars[1].close=1017.0;
      bars[2].server_open=1767670501; bars[2].server_close=1767670800;
      bars[2].open=1016.0; bars[2].high=1020.0; bars[2].low=1012.0; bars[2].close=1017.0;
      bars[3].server_open=1767670800; bars[3].server_close=1767671100;
      bars[3].open=1016.0; bars[3].high=1020.0; bars[3].low=1012.0; bars[3].close=1017.0;
      bars[4].server_open=1767671100; bars[4].server_close=1767671400;
      bars[4].open=1016.0; bars[4].high=1020.0; bars[4].low=1012.0; bars[4].close=1017.0;
      bars[5].server_open=1767671400; bars[5].server_close=1767671700;
      bars[5].open=1016.0; bars[5].high=1020.0; bars[5].low=1012.0; bars[5].close=1017.0;
      bars[6].server_open=1767671700; bars[6].server_close=1767672000;
      bars[6].open=1021.0; bars[6].high=1022.0; bars[6].low=1015.0; bars[6].close=1018.0;
      p.direction="long"; p.entry=1000.0; p.initial_stop=990.0; p.current_stop=990.0; p.original_atr=4.0;
      p.original_tick_size=0.01; p.prior_above_one=true;
      bool proposed=AZBEProposal(bars,p,0.013,1.0,sl,earned);
      AZAssert(proposed==false && earned==true,"reference_gap");
   }
   {
      AZBar bars[]; ArrayResize(bars,7); AZPositionState p; double sl=0; bool earned=false;
      bars[0].server_open=1767669900; bars[0].server_close=1767670200;
      bars[0].open=1016.0; bars[0].high=1020.0; bars[0].low=1012.0; bars[0].close=1017.0;
      bars[1].server_open=1767670200; bars[1].server_close=1767670500;
      bars[1].open=1016.0; bars[1].high=1020.0; bars[1].low=1012.0; bars[1].close=1017.0;
      bars[2].server_open=1767670500; bars[2].server_close=1767670800;
      bars[2].open=1016.0; bars[2].high=1020.0; bars[2].low=1012.0; bars[2].close=1017.0;
      bars[3].server_open=1767670800; bars[3].server_close=1767671100;
      bars[3].open=1016.0; bars[3].high=1020.0; bars[3].low=1012.0; bars[3].close=1017.0;
      bars[4].server_open=1767671100; bars[4].server_close=1767671400;
      bars[4].open=1016.0; bars[4].high=1020.0; bars[4].low=1012.0; bars[4].close=1017.0;
      bars[5].server_open=1767671400; bars[5].server_close=1767671700;
      bars[5].open=1016.0; bars[5].high=1020.0; bars[5].low=1012.0; bars[5].close=1017.0;
      bars[6].server_open=1767671700; bars[6].server_close=1767672000;
      bars[6].open=1021.0; bars[6].high=1022.0; bars[6].low=1015.0; bars[6].close=1018.0;
      p.direction="long"; p.entry=1000.0; p.initial_stop=990.0; p.current_stop=1000.02; p.original_atr=4.0;
      p.original_tick_size=0.01; p.prior_above_one=true;
      bool proposed=AZBEProposal(bars,p,0.013,1.0,sl,earned);
      AZAssert(proposed==false && earned==true,"reference_no_improvement");
   }
   {
      AZBar bars[]; ArrayResize(bars,7); AZPositionState p; double sl=0; bool earned=false;
      bars[0].server_open=1767669900; bars[0].server_close=1767670200;
      bars[0].open=984.0; bars[0].high=988.0; bars[0].low=980.0; bars[0].close=983.0;
      bars[1].server_open=1767670200; bars[1].server_close=1767670500;
      bars[1].open=984.0; bars[1].high=988.0; bars[1].low=980.0; bars[1].close=983.0;
      bars[2].server_open=1767670500; bars[2].server_close=1767670800;
      bars[2].open=984.0; bars[2].high=988.0; bars[2].low=980.0; bars[2].close=983.0;
      bars[3].server_open=1767670800; bars[3].server_close=1767671100;
      bars[3].open=984.0; bars[3].high=988.0; bars[3].low=980.0; bars[3].close=983.0;
      bars[4].server_open=1767671100; bars[4].server_close=1767671400;
      bars[4].open=984.0; bars[4].high=988.0; bars[4].low=980.0; bars[4].close=983.0;
      bars[5].server_open=1767671400; bars[5].server_close=1767671700;
      bars[5].open=984.0; bars[5].high=988.0; bars[5].low=980.0; bars[5].close=983.0;
      bars[6].server_open=1767671700; bars[6].server_close=1767672000;
      bars[6].open=979.0; bars[6].high=985.0; bars[6].low=978.0; bars[6].close=982.0;
      p.direction="short"; p.entry=1000.0; p.initial_stop=1010.0; p.current_stop=1010.0; p.original_atr=4.0;
      p.original_tick_size=0.01; p.prior_above_one=true;
      bool proposed=AZBEProposal(bars,p,0.013,1.0,sl,earned);
      AZAssert(proposed==true && earned==true && MathAbs(sl-999.98)<1e-8,"reference_short_cost_rounding");
   }
   {
      AZBar bars[]; ArrayResize(bars,7); AZPositionState p; double sl=0; bool earned=false;
      bars[0].server_open=1767669900; bars[0].server_close=1767670200;
      bars[0].open=984.0; bars[0].high=988.0; bars[0].low=980.0; bars[0].close=983.0;
      bars[1].server_open=1767670200; bars[1].server_close=1767670500;
      bars[1].open=984.0; bars[1].high=988.0; bars[1].low=980.0; bars[1].close=983.0;
      bars[2].server_open=1767670500; bars[2].server_close=1767670800;
      bars[2].open=984.0; bars[2].high=988.0; bars[2].low=980.0; bars[2].close=983.0;
      bars[3].server_open=1767670800; bars[3].server_close=1767671100;
      bars[3].open=984.0; bars[3].high=988.0; bars[3].low=980.0; bars[3].close=983.0;
      bars[4].server_open=1767671100; bars[4].server_close=1767671400;
      bars[4].open=984.0; bars[4].high=988.0; bars[4].low=980.0; bars[4].close=983.0;
      bars[5].server_open=1767671400; bars[5].server_close=1767671700;
      bars[5].open=984.0; bars[5].high=988.0; bars[5].low=980.0; bars[5].close=983.0;
      bars[6].server_open=1767671700; bars[6].server_close=1767672000;
      bars[6].open=979.0; bars[6].high=985.0; bars[6].low=978.0; bars[6].close=989.0;
      p.direction="short"; p.entry=1000.0; p.initial_stop=1010.0; p.current_stop=1010.0; p.original_atr=4.0;
      p.original_tick_size=0.01; p.prior_above_one=false;
      bool proposed=AZBEProposal(bars,p,0.013,1.0,sl,earned);
      AZAssert(proposed==false && earned==false,"reference_short_ask_equality");
   }
   {
      AZBar bars[]; ArrayResize(bars,7); AZPositionState p; double sl=0; bool earned=false;
      bars[0].server_open=1767669900; bars[0].server_close=1767670200;
      bars[0].open=984.0; bars[0].high=988.0; bars[0].low=980.0; bars[0].close=983.0;
      bars[1].server_open=1767670200; bars[1].server_close=1767670500;
      bars[1].open=984.0; bars[1].high=988.0; bars[1].low=980.0; bars[1].close=983.0;
      bars[2].server_open=1767670500; bars[2].server_close=1767670800;
      bars[2].open=984.0; bars[2].high=988.0; bars[2].low=980.0; bars[2].close=983.0;
      bars[3].server_open=1767670800; bars[3].server_close=1767671100;
      bars[3].open=984.0; bars[3].high=988.0; bars[3].low=980.0; bars[3].close=983.0;
      bars[4].server_open=1767671100; bars[4].server_close=1767671400;
      bars[4].open=984.0; bars[4].high=988.0; bars[4].low=980.0; bars[4].close=983.0;
      bars[5].server_open=1767671400; bars[5].server_close=1767671700;
      bars[5].open=984.0; bars[5].high=988.0; bars[5].low=980.0; bars[5].close=983.0;
      bars[6].server_open=1767671700; bars[6].server_close=1767672000;
      bars[6].open=979.0; bars[6].high=985.0; bars[6].low=978.0; bars[6].close=988.99;
      p.direction="short"; p.entry=1000.0; p.initial_stop=1010.0; p.current_stop=1010.0; p.original_atr=4.0;
      p.original_tick_size=0.01; p.prior_above_one=false;
      bool proposed=AZBEProposal(bars,p,0.013,1.0,sl,earned);
      AZAssert(proposed==false && earned==true,"reference_short_ask_next_tick");
   }
   {
      AZBar bars[]; ArrayResize(bars,7); AZPositionState p; double sl=0; bool earned=false;
      bars[0].server_open=1767669900; bars[0].server_close=1767670200;
      bars[0].open=984.0; bars[0].high=988.0; bars[0].low=980.0; bars[0].close=983.0;
      bars[1].server_open=1767670200; bars[1].server_close=1767670500;
      bars[1].open=984.0; bars[1].high=988.0; bars[1].low=980.0; bars[1].close=983.0;
      bars[2].server_open=1767670500; bars[2].server_close=1767670800;
      bars[2].open=984.0; bars[2].high=988.0; bars[2].low=980.0; bars[2].close=983.0;
      bars[3].server_open=1767670800; bars[3].server_close=1767671100;
      bars[3].open=984.0; bars[3].high=988.0; bars[3].low=980.0; bars[3].close=983.0;
      bars[4].server_open=1767671100; bars[4].server_close=1767671400;
      bars[4].open=984.0; bars[4].high=988.0; bars[4].low=980.0; bars[4].close=983.0;
      bars[5].server_open=1767671400; bars[5].server_close=1767671700;
      bars[5].open=984.0; bars[5].high=988.0; bars[5].low=980.0; bars[5].close=983.0;
      bars[6].server_open=1767671700; bars[6].server_close=1767672000;
      bars[6].open=979.0; bars[6].high=985.0; bars[6].low=978.0; bars[6].close=982.0;
      p.direction="short"; p.entry=1000.0; p.initial_stop=1010.0; p.current_stop=1010.0; p.original_atr=4.0;
      p.original_tick_size=0.01; p.prior_above_one=true;
      bool proposed=AZBEProposal(bars,p,0.013,25.0,sl,earned);
      AZAssert(proposed==true && earned==true && MathAbs(sl-999.98)<1e-8,"reference_short_bid_distance_kept");
   }
   {
      AZBar bars[]; ArrayResize(bars,7); AZPositionState p; double sl=0; bool earned=false;
      bars[0].server_open=1767669900; bars[0].server_close=1767670200;
      bars[0].open=1016.0; bars[0].high=1020.0; bars[0].low=1012.0; bars[0].close=1017.0;
      bars[1].server_open=1767670200; bars[1].server_close=1767670500;
      bars[1].open=1016.0; bars[1].high=1020.0; bars[1].low=1012.0; bars[1].close=1017.0;
      bars[2].server_open=1767670500; bars[2].server_close=1767670800;
      bars[2].open=1016.0; bars[2].high=1020.0; bars[2].low=1012.0; bars[2].close=1017.0;
      bars[3].server_open=1767670800; bars[3].server_close=1767671100;
      bars[3].open=1016.0; bars[3].high=1020.0; bars[3].low=1012.0; bars[3].close=1017.0;
      bars[4].server_open=1767671100; bars[4].server_close=1767671400;
      bars[4].open=1016.0; bars[4].high=1020.0; bars[4].low=1012.0; bars[4].close=1017.0;
      bars[5].server_open=1767671400; bars[5].server_close=1767671700;
      bars[5].open=1016.0; bars[5].high=1020.0; bars[5].low=1012.0; bars[5].close=1017.0;
      bars[6].server_open=1767671700; bars[6].server_close=1767672000;
      bars[6].open=1021.0; bars[6].high=1022.0; bars[6].low=1015.0; bars[6].close=1018.0;
      p.direction="long"; p.entry=1000.0; p.initial_stop=990.0; p.current_stop=990.0; p.original_atr=4.0;
      p.original_tick_size=0.25; p.prior_above_one=true;
      bool proposed=AZBEProposal(bars,p,0.26,1.0,sl,earned);
      AZAssert(proposed==true && earned==true && MathAbs(sl-1000.5)<1e-8,"reference_long_nondecimal_tick");
   }
   {
      AZBar bars[]; ArrayResize(bars,7); AZPositionState p; double sl=0; bool earned=false;
      bars[0].server_open=1767669900; bars[0].server_close=1767670200;
      bars[0].open=984.0; bars[0].high=988.0; bars[0].low=980.0; bars[0].close=983.0;
      bars[1].server_open=1767670200; bars[1].server_close=1767670500;
      bars[1].open=984.0; bars[1].high=988.0; bars[1].low=980.0; bars[1].close=983.0;
      bars[2].server_open=1767670500; bars[2].server_close=1767670800;
      bars[2].open=984.0; bars[2].high=988.0; bars[2].low=980.0; bars[2].close=983.0;
      bars[3].server_open=1767670800; bars[3].server_close=1767671100;
      bars[3].open=984.0; bars[3].high=988.0; bars[3].low=980.0; bars[3].close=983.0;
      bars[4].server_open=1767671100; bars[4].server_close=1767671400;
      bars[4].open=984.0; bars[4].high=988.0; bars[4].low=980.0; bars[4].close=983.0;
      bars[5].server_open=1767671400; bars[5].server_close=1767671700;
      bars[5].open=984.0; bars[5].high=988.0; bars[5].low=980.0; bars[5].close=983.0;
      bars[6].server_open=1767671700; bars[6].server_close=1767672000;
      bars[6].open=979.0; bars[6].high=985.0; bars[6].low=978.0; bars[6].close=982.0;
      p.direction="short"; p.entry=1000.0; p.initial_stop=1010.0; p.current_stop=1010.0; p.original_atr=4.0;
      p.original_tick_size=0.25; p.prior_above_one=true;
      bool proposed=AZBEProposal(bars,p,0.26,1.0,sl,earned);
      AZAssert(proposed==true && earned==true && MathAbs(sl-999.5)<1e-8,"reference_short_nondecimal_tick");
   }
}
#endif
