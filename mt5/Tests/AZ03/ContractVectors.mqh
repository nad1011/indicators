// Generated from .tmp/az03-native-reference-final. Do not edit expectations.
#ifndef AZ03_CONTRACT_VECTORS_MQH
#define AZ03_CONTRACT_VECTORS_MQH
#define AZ_IDENTITY_VECTOR_COUNT 49
#define AZ_COMBINED_ID "6eca770927c8fcf2ffb3fc84"
#define AZ_EMPTY_ID "e3b0c44298fc1c149afbf4c8"
void AZLoadVector(int index,AZIdentityPart &part,string &expected,string &id)
{
   ArrayResize(part.tokens,0);
   switch(index)
   {
      case 0:
         expected="None"; id="dc937b59892604f5a86ac969";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="null"; part.tokens[0].value="";
         break;
      case 1:
         expected="False"; id="60a33e6cf5151f2d52eddae9";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="bool"; part.tokens[0].value="False";
         break;
      case 2:
         expected="True"; id="3cbc87c7681f34db4617feaa";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="bool"; part.tokens[0].value="True";
         break;
      case 3:
         expected="0"; id="5feceb66ffc86f38d952786c";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="int"; part.tokens[0].value="0";
         break;
      case 4:
         expected="-17"; id="d3471dcc109cd382f5e09a64";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="int"; part.tokens[0].value="-17";
         break;
      case 5:
         expected="9007199254740993"; id="a1c367c29158357e62a3ff5d";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="int"; part.tokens[0].value="9007199254740993";
         break;
      case 6:
         expected="0.0"; id="8aed642bf5118b9d3c859bd4";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="float"; part.tokens[0].value="0.0";
         break;
      case 7:
         expected="-0.0"; id="c26617c7ccbcaa6631b45d85";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="float"; part.tokens[0].value="-0.0";
         break;
      case 8:
         expected="2.25"; id="4cc23abdbdc20da8971c8095";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="float"; part.tokens[0].value="2.25";
         break;
      case 9:
         expected="1e-05"; id="5a9530d3c6d5faad6ba8afe1";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="float"; part.tokens[0].value="1e-05";
         break;
      case 10:
         expected="0.0001"; id="e539aebac7fd2ed8aba8854f";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="float"; part.tokens[0].value="0.0001";
         break;
      case 11:
         expected="1000000000000000.0"; id="c02731631f61648f06ba5501";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="float"; part.tokens[0].value="1000000000000000.0";
         break;
      case 12:
         expected="1e+16"; id="a144838520595009e7daf5af";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="float"; part.tokens[0].value="1e+16";
         break;
      case 13:
         expected="1e+23"; id="0b1af6b73e932475817f8eb6";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="float"; part.tokens[0].value="1e+23";
         break;
      case 14:
         expected="5e-324"; id="c46e7ca1be4c8734f373a565";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="float"; part.tokens[0].value="5e-324";
         break;
      case 15:
         expected="2.2250738585072014e-308"; id="8d51a73768cb59d15302f6b0";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="float"; part.tokens[0].value="2.2250738585072014e-308";
         break;
      case 16:
         expected="1.2345678901234567"; id="05c9e796f4a020a2e0cb1008";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="float"; part.tokens[0].value="1.2345678901234567";
         break;
      case 17:
         expected="1.0000000000000002"; id="19119a03721db7fc2a2f06af";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="float"; part.tokens[0].value="1.0000000000000002";
         break;
      case 18:
         expected="0.8455124082255701"; id="91e0086faf38ba1c9d77138c";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="float"; part.tokens[0].value="0.8455124082255701";
         break;
      case 19:
         expected="-1e-05"; id="ad44df1b750e8d2f29b5e909";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="float"; part.tokens[0].value="-1e-05";
         break;
      case 20:
         expected="-0.0001"; id="222a078a380d8532bb6bc925";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="float"; part.tokens[0].value="-0.0001";
         break;
      case 21:
         expected="1e-06"; id="1187132475a4431d8ce6b306";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="float"; part.tokens[0].value="1e-06";
         break;
      case 22:
         expected="999999999999999.9"; id="c24dbe9f4f70ca038fd03961";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="float"; part.tokens[0].value="999999999999999.9";
         break;
      case 23:
         expected="1000000000000000.1"; id="eb7d4ec4bd9860468c5a0e64";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="float"; part.tokens[0].value="1000000000000000.1";
         break;
      case 24:
         expected="1.0000000000000002e+16"; id="0c54c88fb648e9c9e98741a0";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="float"; part.tokens[0].value="1.0000000000000002e+16";
         break;
      case 25:
         expected="1.7976931348623157e+308"; id="c2784e1abd6317452708f3fb";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="float"; part.tokens[0].value="1.7976931348623157e+308";
         break;
      case 26:
         expected="plain|part"; id="374bc8cc3599b8934561daa3";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="str"; part.tokens[0].value="plain|part";
         break;
      case 27:
         expected="quotes'\"\\\n\t"; id="d8c78c6f4b07f4fd07f078ae";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="str"; part.tokens[0].value="quotes'\"\\\n\t";
         break;
      case 28:
         expected="Việt Nam"; id="7831582cb944e4fd45dc7191";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="str"; part.tokens[0].value="Việt Nam";
         break;
      case 29:
         expected=""; id="620bfdaa346b088fb49998d9";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="str"; part.tokens[0].value="";
         break;
      case 30:
         expected="2026-01-02 03:04:05.123456+00:00"; id="ee5cf4ec0599ec3d5b1c6ce7";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="datetime"; part.tokens[0].value="2026-01-02T03:04:05.123456+00:00";
         break;
      case 31:
         expected="2026-01-02 00:00:00+07:00"; id="e2dc78d231f3032a4f3b901e";
         ArrayResize(part.tokens,1);
         part.tokens[0].kind="datetime"; part.tokens[0].value="2026-01-02T00:00:00+07:00";
         break;
      case 32:
         expected="()"; id="2e38e77b22c314a449e91faf";
         ArrayResize(part.tokens,2);
         part.tokens[0].kind="tuple"; part.tokens[0].value="";
         part.tokens[1].kind="end"; part.tokens[1].value="";
         break;
      case 33:
         expected="('only',)"; id="548ba7cb7eb1cf91267e8628";
         ArrayResize(part.tokens,3);
         part.tokens[0].kind="tuple"; part.tokens[0].value="";
         part.tokens[1].kind="str"; part.tokens[1].value="only";
         part.tokens[2].kind="end"; part.tokens[2].value="";
         break;
      case 34:
         expected="('a', True, None, (1, 2))"; id="bc9042c367ef676f5a13b9a3";
         ArrayResize(part.tokens,9);
         part.tokens[0].kind="tuple"; part.tokens[0].value="";
         part.tokens[1].kind="str"; part.tokens[1].value="a";
         part.tokens[2].kind="bool"; part.tokens[2].value="True";
         part.tokens[3].kind="null"; part.tokens[3].value="";
         part.tokens[4].kind="tuple"; part.tokens[4].value="";
         part.tokens[5].kind="int"; part.tokens[5].value="1";
         part.tokens[6].kind="int"; part.tokens[6].value="2";
         part.tokens[7].kind="end"; part.tokens[7].value="";
         part.tokens[8].kind="end"; part.tokens[8].value="";
         break;
      case 35:
         expected="{'z': 1, 'a': False}"; id="52e5eb053712175bfc42534d";
         ArrayResize(part.tokens,6);
         part.tokens[0].kind="dict"; part.tokens[0].value="";
         part.tokens[1].kind="str"; part.tokens[1].value="z";
         part.tokens[2].kind="int"; part.tokens[2].value="1";
         part.tokens[3].kind="str"; part.tokens[3].value="a";
         part.tokens[4].kind="bool"; part.tokens[4].value="False";
         part.tokens[5].kind="end"; part.tokens[5].value="";
         break;
      case 36:
         expected="{'a': False, 'z': 1}"; id="24407598db90c9dc66616865";
         ArrayResize(part.tokens,6);
         part.tokens[0].kind="dict"; part.tokens[0].value="";
         part.tokens[1].kind="str"; part.tokens[1].value="a";
         part.tokens[2].kind="bool"; part.tokens[2].value="False";
         part.tokens[3].kind="str"; part.tokens[3].value="z";
         part.tokens[4].kind="int"; part.tokens[4].value="1";
         part.tokens[5].kind="end"; part.tokens[5].value="";
         break;
      case 37:
         expected="{'clock': datetime.datetime(2026, 1, 2, 0, 0, tzinfo=datetime.timezone.utc)}"; id="1f765ab57a06cf9622ae2bde";
         ArrayResize(part.tokens,4);
         part.tokens[0].kind="dict"; part.tokens[0].value="";
         part.tokens[1].kind="str"; part.tokens[1].value="clock";
         part.tokens[2].kind="datetime"; part.tokens[2].value="2026-01-02T00:00:00+00:00";
         part.tokens[3].kind="end"; part.tokens[3].value="";
         break;
      case 38:
         expected="(datetime.datetime(2026, 1, 2, 0, 0, tzinfo=datetime.timezone(datetime.timedelta(days=-1, seconds=68400))),)"; id="46f52737aab506f9859be1e9";
         ArrayResize(part.tokens,3);
         part.tokens[0].kind="tuple"; part.tokens[0].value="";
         part.tokens[1].kind="datetime"; part.tokens[1].value="2026-01-02T00:00:00-05:00";
         part.tokens[2].kind="end"; part.tokens[2].value="";
         break;
      case 39:
         expected="(datetime.datetime(2026, 1, 2, 3, 4, 5, 1, tzinfo=datetime.timezone.utc),)"; id="231a193437f15a1b44e5a79f";
         ArrayResize(part.tokens,3);
         part.tokens[0].kind="tuple"; part.tokens[0].value="";
         part.tokens[1].kind="datetime"; part.tokens[1].value="2026-01-02T03:04:05.000001+00:00";
         part.tokens[2].kind="end"; part.tokens[2].value="";
         break;
      case 40:
         expected="DeliveryRule(activation='respected')"; id="cb5fc4aaf329795d7ffead5a";
         ArrayResize(part.tokens,4);
         part.tokens[0].kind="rule"; part.tokens[0].value="DeliveryRule";
         part.tokens[1].kind="field"; part.tokens[1].value="activation";
         part.tokens[2].kind="str"; part.tokens[2].value="respected";
         part.tokens[3].kind="end"; part.tokens[3].value="";
         break;
      case 41:
         expected="SignalRule(h1_pivot_width=1, h1_hours=24, zone_bars=30, sweep_bars=12, sweep_required=True, entry_mode='inversion')"; id="649262c875ff26e319105da4";
         ArrayResize(part.tokens,14);
         part.tokens[0].kind="rule"; part.tokens[0].value="SignalRule";
         part.tokens[1].kind="field"; part.tokens[1].value="h1_pivot_width";
         part.tokens[2].kind="int"; part.tokens[2].value="1";
         part.tokens[3].kind="field"; part.tokens[3].value="h1_hours";
         part.tokens[4].kind="int"; part.tokens[4].value="24";
         part.tokens[5].kind="field"; part.tokens[5].value="zone_bars";
         part.tokens[6].kind="int"; part.tokens[6].value="30";
         part.tokens[7].kind="field"; part.tokens[7].value="sweep_bars";
         part.tokens[8].kind="int"; part.tokens[8].value="12";
         part.tokens[9].kind="field"; part.tokens[9].value="sweep_required";
         part.tokens[10].kind="bool"; part.tokens[10].value="True";
         part.tokens[11].kind="field"; part.tokens[11].value="entry_mode";
         part.tokens[12].kind="str"; part.tokens[12].value="inversion";
         part.tokens[13].kind="end"; part.tokens[13].value="";
         break;
      case 42:
         expected="BlockRule(entry='near')"; id="e0e3ffc3640c54b1e802b78e";
         ArrayResize(part.tokens,4);
         part.tokens[0].kind="rule"; part.tokens[0].value="BlockRule";
         part.tokens[1].kind="field"; part.tokens[1].value="entry";
         part.tokens[2].kind="str"; part.tokens[2].value="near";
         part.tokens[3].kind="end"; part.tokens[3].value="";
         break;
      case 43:
         expected="RegionalRule(mode='union', lookback=6, buffer_atr=0.05)"; id="c59e22037a859c1cf2b086f1";
         ArrayResize(part.tokens,8);
         part.tokens[0].kind="rule"; part.tokens[0].value="RegionalRule";
         part.tokens[1].kind="field"; part.tokens[1].value="mode";
         part.tokens[2].kind="str"; part.tokens[2].value="union";
         part.tokens[3].kind="field"; part.tokens[3].value="lookback";
         part.tokens[4].kind="int"; part.tokens[4].value="6";
         part.tokens[5].kind="field"; part.tokens[5].value="buffer_atr";
         part.tokens[6].kind="float"; part.tokens[6].value="0.05";
         part.tokens[7].kind="end"; part.tokens[7].value="";
         break;
      case 44:
         expected="RangeRule(entry='break', trend_filter=True)"; id="61e2b589b7006124038d3d0f";
         ArrayResize(part.tokens,6);
         part.tokens[0].kind="rule"; part.tokens[0].value="RangeRule";
         part.tokens[1].kind="field"; part.tokens[1].value="entry";
         part.tokens[2].kind="str"; part.tokens[2].value="break";
         part.tokens[3].kind="field"; part.tokens[3].value="trend_filter";
         part.tokens[4].kind="bool"; part.tokens[4].value="True";
         part.tokens[5].kind="end"; part.tokens[5].value="";
         break;
      case 45:
         expected="BookRule(sources='both', full_sweep=False, cash_only=False)"; id="c9fbf942ea1f2140edf71133";
         ArrayResize(part.tokens,8);
         part.tokens[0].kind="rule"; part.tokens[0].value="BookRule";
         part.tokens[1].kind="field"; part.tokens[1].value="sources";
         part.tokens[2].kind="str"; part.tokens[2].value="both";
         part.tokens[3].kind="field"; part.tokens[3].value="full_sweep";
         part.tokens[4].kind="bool"; part.tokens[4].value="False";
         part.tokens[5].kind="field"; part.tokens[5].value="cash_only";
         part.tokens[6].kind="bool"; part.tokens[6].value="False";
         part.tokens[7].kind="end"; part.tokens[7].value="";
         break;
      case 46:
         expected="M5ProtectionRule(mode='s04_required')"; id="0c87f53e20454151d5e495bc";
         ArrayResize(part.tokens,4);
         part.tokens[0].kind="rule"; part.tokens[0].value="M5ProtectionRule";
         part.tokens[1].kind="field"; part.tokens[1].value="mode";
         part.tokens[2].kind="str"; part.tokens[2].value="s04_required";
         part.tokens[3].kind="end"; part.tokens[3].value="";
         break;
      case 47:
         expected="M5ProtectionRule(mode='both_optional')"; id="0598e535d3db466963807a23";
         ArrayResize(part.tokens,4);
         part.tokens[0].kind="rule"; part.tokens[0].value="M5ProtectionRule";
         part.tokens[1].kind="field"; part.tokens[1].value="mode";
         part.tokens[2].kind="str"; part.tokens[2].value="both_optional";
         part.tokens[3].kind="end"; part.tokens[3].value="";
         break;
      case 48:
         expected="TrendGateRule(s04=False, opening=True)"; id="fc3646a3e28e37f6b0b609a2";
         ArrayResize(part.tokens,6);
         part.tokens[0].kind="rule"; part.tokens[0].value="TrendGateRule";
         part.tokens[1].kind="field"; part.tokens[1].value="s04";
         part.tokens[2].kind="bool"; part.tokens[2].value="False";
         part.tokens[3].kind="field"; part.tokens[3].value="opening";
         part.tokens[4].kind="bool"; part.tokens[4].value="True";
         part.tokens[5].kind="end"; part.tokens[5].value="";
         break;
   }
}
#endif
