# Local trend pullback implementation

1. RED mirrored priorEMA/priorATR/firsttouch/laterrecovery/fulllegstop/token/prefix
   fixtures in tests/test_trend_value_pullback.py.
2. Implement immutable ValuePullbackRule and scan(bars,contexts,spec,rule) in
   trend_value_pullback.py. Test EMA50invalidation, weakfirstextremebreak,
   expiry/freshreferences/gap100barwarmup/cashDST/longonly/futureH1.
3. Reuse reviewedfixedaccount; test sourcecontractactualquote/TP2.25/stop/risk.
4. Independentpre-runreview, freshintegrity/nativechecks; freezeallmodules;
   run_trend_value_pullback.py actualS04+U01–U04, allmonthlycycles/dispositions.
5. Independentaudit actualsources/accounts/BE/quality/locks/financing/floor/margin.
6. Update overview withfixedTPonlydefault; fulltests/browser/hashverification.
