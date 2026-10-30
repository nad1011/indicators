#ifndef AZ03_CONTRACT_CASES_MQH
#define AZ03_CONTRACT_CASES_MQH
#include "Types.mqh"
#include "Wire.mqh"
#include "Identity.mqh"
#include "Numeric.mqh"
#include "ContractVectors.mqh"
#include "RawProofCodecCases.mqh"
string AZContractCases()
{
   AZError error;
   AZRawProofCodecCases();
   // Valid zero-byte preimages arise before any operating coverage is consumed.
   // Literal standard vectors are independent of the helper under test.
   uchar zero_bytes[]; string binary_digest="unmodified",text_digest="unmodified";
   string empty_sha="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855";
   AZAssert(AZBinaryDigest(zero_bytes,binary_digest) && binary_digest==empty_sha,"empty_binary_sha256");
   AZAssert(AZOperatingTextDigest("",text_digest) && text_digest==empty_sha,"empty_operating_text_sha256");
   AZAssert(AZOperatingTextDigest("abc",text_digest) && text_digest=="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
            "nonempty_operating_text_sha256_unchanged");
   string texts="[",ids="[";
   AZIdentityPart all_parts[]; ArrayResize(all_parts,AZ_IDENTITY_VECTOR_COUNT);
   for(int i=0;i<AZ_IDENTITY_VECTOR_COUNT;i++)
   {
      AZIdentityPart part; string expected,wanted,text,id;
      AZLoadVector(i,part,expected,wanted);
      all_parts[i]=part;
      AZIdentityPart parts[]; ArrayResize(parts,1); parts[0]=part;
      bool ok=AZPythonPart(part,text,error) && AZStableId(parts,id,error);
      AZAssert(ok && text==expected && id==wanted,"python_identity_"+IntegerToString(i));
      if(i>0) { texts+=","; ids+=","; }
      texts+=AZJsonString(text); ids+=AZJsonString(id);
   }
   texts+="]"; ids+="]";
   string combined,empty; AZIdentityPart no_parts[];
   AZAssert(AZStableId(all_parts,combined,error) && combined==AZ_COMBINED_ID,"combined_identity");
   bool empty_ok=AZStableId(no_parts,empty,error);
   AZAssert(!empty_ok && error.code!="","unsupported_zero_part_identity");
   AZIdentityPart bad; ArrayResize(bad.tokens,1);
   bad.tokens[0].kind="unsupported"; bad.tokens[0].value="";
   string rejected;
   bool undeclared_rejected=!AZPythonPart(bad,rejected,error) && error.code!="";
   ArrayResize(bad.tokens,3); bad.tokens[0].kind="tuple"; bad.tokens[0].value="";
   bad.tokens[1].kind="str"; bad.tokens[1].value="​";
   bad.tokens[2].kind="end"; bad.tokens[2].value="";
   AZAssert(undeclared_rejected && !AZPythonPart(bad,rejected,error),"unsupported_identity");
   ArrayResize(bad.tokens,1);
   bad.tokens[0].kind="rule"; bad.tokens[0].value="UndeclaredRule";
   AZAssert(!AZPythonPart(bad,rejected,error),"undeclared_rule");
   bad.tokens[0].kind="tuple";
   AZAssert(!AZPythonPart(bad,rejected,error),"unterminated_tuple");
   bad.tokens[0].kind="float"; bad.tokens[0].value="nan";
   AZAssert(!AZPythonPart(bad,rejected,error),"nonfinite_identity_float");
   bad.tokens[0].kind="int"; bad.tokens[0].value="1.0";
   AZAssert(!AZPythonPart(bad,rejected,error),"unsupported_integer");
   bad.tokens[0].kind="datetime"; bad.tokens[0].value="2026-02-30T00:00:00+00:00";
   AZAssert(!AZPythonPart(bad,rejected,error),"invalid_datetime");
   bad.tokens[0].value="2026-01-02T00:00:00-00:00";
   bool negative_zero_accepted=AZPythonPart(bad,rejected,error);
   string negative_zero_error=error.code;
   AZAssert(!negative_zero_accepted && rejected=="" && negative_zero_error=="unsupported_datetime",
            "negative_zero_datetime_identity");
   bad.tokens[0].value="2026-01-02T00:00:00.000000+00:00";
   AZAssert(!AZPythonPart(bad,rejected,error) && error.code=="unsupported_datetime",
            "zero_microsecond_datetime_identity");
   ArrayResize(bad.tokens,2); bad.tokens[0].kind="null"; bad.tokens[0].value="";
   bad.tokens[1]=bad.tokens[0];
   AZAssert(!AZPythonPart(bad,rejected,error),"trailing_identity_token");
   bad.tokens[0].kind="dict"; bad.tokens[1].kind="end"; bad.tokens[1].value="";
   ArrayResize(bad.tokens,3); bad.tokens[1].kind="str"; bad.tokens[1].value="key";
   bad.tokens[2].kind="end"; bad.tokens[2].value="";
   AZAssert(!AZPythonPart(bad,rejected,error),"missing_dict_value");
   ArrayResize(bad.tokens,67);
   for(int j=0;j<33;j++) { bad.tokens[j].kind="tuple"; bad.tokens[j].value=""; }
   bad.tokens[33].kind="null"; bad.tokens[33].value="";
   for(int j=34;j<67;j++) { bad.tokens[j].kind="end"; bad.tokens[j].value=""; }
   AZAssert(!AZPythonPart(bad,rejected,error),"identity_depth_limit");
   AZEvent event; event.id="e1"; event.utc="2026-01-01T00:00:00+00:00";
   event.binding.server="demo"; event.binding.login="9007199254740993";
   event.binding.symbol="NAS100"; event.binding.magic="260324";
   event.name="fill"; event.ticket="9007199254740993"; event.money=100;
   string wire;
   bool encoded=AZEncodeEvent(event,wire,error);
   AZAssert(encoded && StringFind(wire,"\"ticket\":\"9007199254740993\"")>=0,
            "large_ticket");
   string actual_event=encoded ? wire : "{}";
   event.binding.login="";
   AZAssert(!AZEncodeEvent(event,wire,error),"missing_binding");
   event.binding.login="9007199254740993"; event.version="az03-native-v2";
   AZAssert(!AZEncodeEvent(event,wire,error),"undeclared_wire_version");
   event.version="az03-native-v1"; event.money=MathSqrt(-1.0);
   AZAssert(!AZEncodeEvent(event,wire,error),"nonfinite_money");
   event.money=100; event.utc="2026-01-01T00:00:00Z";
   AZAssert(AZEncodeEvent(event,wire,error),"utc_z_wire");
   event.name="quote\"\\\n";
   AZAssert(AZEncodeEvent(event,wire,error) && StringFind(wire,"quote\\\"\\\\\\u000a")>=0,
            "wire_string_escaping");
   string invalid_utc[]={"2026-01-01X00:00:00+00:00","2026-01-01 00:00:00+00:00",
      "2026-01-01T00:00:00.000000+00:00","2026-01-01T00:00:00.1Z",
      "2026-01-01T00:00:00-00:00","2026-01-01T00:00:00+07:00"};
   for(int k=0;k<ArraySize(invalid_utc);k++)
   {
      event.utc=invalid_utc[k];
      AZAssert(!AZEncodeEvent(event,wire,error) && wire=="" && error.code=="wire_time",
               "wire_utc_grammar_"+IntegerToString(k));
   }
   event.utc="2026-01-01T00:00:00.123456Z";
   AZAssert(AZEncodeEvent(event,wire,error),"wire_utc_microseconds");
   event.binding.login="wrong123account";
   AZAssert(!AZEncodeEvent(event,wire,error),"wire_login_digits");
   event.binding.login="9007199254740993"; event.binding.magic="wrong123account";
   AZAssert(!AZEncodeEvent(event,wire,error),"wire_magic_digits");
   event.binding.magic="260324"; event.ticket="wrong123account";
   AZAssert(!AZEncodeEvent(event,wire,error),"wire_ticket_digits");
   event.ticket="9007199254740993"; event.time_basis="broker";
   AZAssert(!AZEncodeEvent(event,wire,error),"wire_event_basis");
   bool exact=AZBeyond(100.01,100.0,0.01,1);
   bool below=AZBeyond(100.009999999,100.0,0.01,1);
   AZAssert(exact && !below,"tick_threshold");
   AZAssert(AZBeyond(99.99,100,0.01,-1),"short_tick_threshold");
   double up=AZOutward(100.001,0.01,true),down=AZOutward(100.001,0.01,false);
   AZAssert(up==100.01 && down==100,"outward_direction");
   AZAssert(AZOutward(-100.001,0.01,true)==-100 &&
            AZOutward(-100.001,0.01,false)==-100.01,"negative_outward_direction");
   double result=0;
   AZAssert(!AZOutwardChecked(1e30,0.01,true,result,error) && error.code=="numeric_overflow",
            "rational_overflow");
   AZAssert(!AZOutwardChecked(100,0,true,result,error),"invalid_tick");
   bool comparison=true;
   AZAssert(!AZBeyondChecked(100,100,0.01,0,comparison,error) && !comparison,"invalid_sign");
   AZAssert(!AZBeyondChecked(1e30,100,0.01,1,comparison,error) && !comparison &&
            error.code=="numeric_overflow","comparison_overflow");
   AZDecimal decimal;
   AZAssert(!AZDecimalParse("1.2.3",decimal,error),"invalid_decimal");
   AZAssert(!AZDecimalParse("9223372036854775808",decimal,error) && error.code=="numeric_overflow",
            "coefficient_overflow");
   AZAssert(!AZDecimalParse("0.0000000000000000001",decimal,error),"scale_overflow");
   AZAssert(AZOutward(100,0.01,true)==100 && AZOutward(100,0.01,false)==100,"exact_outward");
   AZState state; AZBar bar; AZQuote quote; AZClockMap clock; AZPositionState position;
   AZSymbolSpec spec; AZSetup setup; AZDecision decision; AZAccountSnapshot account;
   AZCosts costs; AZPlan plan; AZDailyEvidence daily; AZIntent intent; AZHealth health;
   ArrayResize(state.positions,20);
   AZAssert(ArraySize(state.positions)==20 && !bar.spread.present && !bar.utc_open.present &&
            !quote.envelope.utc.present && !clock.verified && !position.last_bar_id.present &&
            !health.ready && spec.currency=="USD" && !setup.fvg_time.present && !decision.allowed &&
            !account.hedge && !costs.commission.present && plan.lots==0 && !daily.verified &&
            !intent.ticket.present,"typed_defaults_and_position_array");
   return "\"clock_contract\":{\"negative_zero_identity_accepted\":"+
      (negative_zero_accepted ? "true" : "false")+",\"negative_zero_identity_error\":"+
      AZJsonString(negative_zero_error)+"},\"python_identity\":{\"texts\":"+texts+",\"ids\":"+ids+"},"+
      "\"large_ticket\":"+actual_event+","+
      "\"tick_threshold\":{\"decisions\":["+(exact ? "true" : "false")+","+
      (below ? "true" : "false")+"]},\"outward\":{\"up\":"+DoubleToString(up,2)+
      ",\"down\":"+DoubleToString(down,2)+"}";
}
#endif
