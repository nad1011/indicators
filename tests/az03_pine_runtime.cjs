// Execute actual Pine functions with a third-party runtime, not source-string assertions.
// TradingView compilation and realtime rollback still require external validation.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const moduleRoot = process.env.PINETS_MODULE || '../.tmp/az03-pine-validation/node_modules/pinets';
const { PineTS, Indicator } = require(moduleRoot);
const file = path.resolve('tradingview/s04_entry_planner.pine');
const source = fs.readFileSync(file, 'utf8');
// Array data has no symbol metadata. Supply the fixture tick; function bodies stay exact.
const core = source.slice(0, source.indexOf('// H1 pure closed-bar timeline'))
    .replace('float tick = syminfo.mintick', 'float tick = 0.01');
const start = Date.UTC(2026, 0, 5, 14, 30);
const bars = Array.from({ length: 8 }, (_, i) => ({
    openTime: start + i * 300000, closeTime: start + (i + 1) * 300000,
    open: 100, high: 102, low: 98, close: 101, volume: 100,
}));
async function run(name, body, wants, data=bars) {
    const pine = new PineTS(data, 'NAS100', '5');
    const out = await pine.run(core + '\n' + body);
    for (const [title, want] of Object.entries(wants)) {
        assert.equal(out.plots[title].data.at(-1).value, want, `${name}: ${title}`);
    }
    console.log(`PASS ${name}`);
}
async function main() {
    await run('H1 consensus requires 100 observed hours and all directional conditions', `
plot(f_trend_sign(106, 104, 103, 102, 99), "warmup")
plot(f_trend_sign(106, 104, 103, 102, 100), "long")
plot(f_trend_sign(98, 100, 101, 102, 100), "short")
plot(f_trend_sign(106, 104, 103, 105, 100), "wrongSlow")
plot(f_trend_sign(106, 104, 105, 102, 100), "wrongSlope")
`, {warmup:0,long:1,short:-1,wrongSlow:0,wrongSlope:0});
    await run('native M5 protection survives until close-break or 60min expiry, resets on gaps', `
array<ProtectPivot> pivots = array.new<ProtectPivot>()
array.push(pivots, ProtectPivot.new(-1, 97, 0, 0, 100000, 300000, 97, 105))
f_update_protection(pivots, 500000, 98, 94, 110, false)
plot(array.size(pivots), "wickKept")
plot(array.first(pivots).legLow, "wickUnion")
f_update_protection(pivots, 500001, 96, 94, 110, false)
plot(array.size(pivots), "closeBroken")
array.push(pivots, ProtectPivot.new(-1, 97, 0, 0, 100000, 300000, 97, 105))
f_update_protection(pivots, 3700000, 98, 98, 104, false)
plot(array.size(pivots), "ageBoundary")
f_update_protection(pivots, 3700001, 98, 98, 104, false)
plot(array.size(pivots), "ageExpired")
array.push(pivots, ProtectPivot.new(-1, 97, 0, 0, 100000, 300000, 97, 105))
f_update_protection(pivots, 500000, 98, 98, 104, true)
plot(array.size(pivots), "gapReset")
`, {wickKept:1,wickUnion:94,closeBroken:0,ageBoundary:1,ageExpired:0,gapReset:0});
    await run('closed-region locks persist, require BOTH fresh extrema and block live overlap', `
Candidate c = Candidate.new()
c.regionLow := 98
c.regionHigh := 103
c.evidence := "new"
c.evidenceKnown := 1100
c.structureKnown := 1200
c.known := 1200
c.lowFormed := 1100
c.highFormed := 900
array<RegionLock> locks = array.new<RegionLock>()
array.push(locks, RegionLock.new(98, 103, "old", 1000, 800))
array<Position> live = array.new<Position>()
plot(f_region_reason(c, locks, live) == "Vùng đã có entry; chờ cấu trúc mới" ? 1 : 0, "oldWing")
c.highFormed := 1100
plot(f_region_reason(c, locks, live) == "" ? 1 : 0, "fresh")
Position p = Position.new()
p.regionLow := 100
p.regionHigh := 106
array.push(live, p)
plot(f_region_reason(c, locks, live) == "Vùng trùng vị thế đang mở" ? 1 : 0, "live")
array.clear(live)
c.evidence := "old"
c.regionLow := 200
c.regionHigh := 210
plot(f_region_reason(c, locks, live) == "Cấu trúc đã có entry" ? 1 : 0, "sameEvidence")
`, {oldWing:1, fresh:1, live:1, sameEvidence:1});
    await run('required S04 protection and optional opening expand full leg before merge', `
Candidate c = Candidate.new()
c.sign := 1
c.source := "IFVG"
c.regionLow := 98
c.regionHigh := 103
c.known := 500000
array<Candidate> candidates = array.new<Candidate>()
array.push(candidates, c)
array<ProtectPivot> pivots = array.new<ProtectPivot>()
plot(array.size(f_protect_candidates(candidates, pivots, 105)), "requiredEmpty")
c.source := "OPENING"
plot(array.size(f_protect_candidates(candidates, pivots, 105)), "optionalKept")
array.push(pivots, ProtectPivot.new(-1, 97, 0, 0, 100000, 300000, 94, 108))
array<Candidate> protected = f_protect_candidates(candidates, pivots, 105)
plot(array.first(protected).regionLow, "lowUnion")
plot(array.first(protected).regionHigh, "highUnion")
`, {requiredEmpty:0, optionalKept:1, lowUnion:94, highUnion:108});
    const openingBars = [
        [100,102,98,101], [101,103,99,102], [102,104,100,103],
        [103,107,102,106], [106,111,105,110], [110,113,109,112],
    ].map(([open,high,low,close],i)=>({...bars[i],open,high,low,close}));
    await run('opening records 15min full range and signals first aligned breakout only', `
var OpeningRange state = OpeningRange.new()
var int count = 0
var float unionLow = na
var float unionHigh = na
Candidate c = f_opening_step(state, ${start}, time, time_close, open, high, low, close, 2, 1, ${start}, false)
if not na(c)
    count += 1
    unionLow := c.regionLow
    unionHigh := c.regionHigh
plot(count, "count")
plot(unionLow, "low")
plot(unionHigh, "high")
`, {count:1,low:98,high:107}, openingBars);
    await run('first rejected breakout is consumed, no later trend retry', `
var OpeningRange state = OpeningRange.new()
var int count = 0
int direction = bar_index == 3 ? -1 : 1
Candidate c = f_opening_step(state, ${start}, time, time_close, open, high, low, close, 2, direction, ${start}, false)
if not na(c)
    count += 1
plot(count, "count")
`, {count:0}, openingBars);
    await run('partial opening range never signals', `
var OpeningRange state = OpeningRange.new()
var int count = 0
Candidate c = f_opening_step(state, ${start}, time, time_close, open, high, low, close, 2, 1, ${start}, false)
if not na(c)
    count += 1
plot(count, "count")
`, {count:0}, openingBars.slice(1));
    const shortBars=openingBars.map(b=>({...b,open:200-b.open,high:200-b.low,
        low:200-b.high,close:200-b.close}));
    await run('mirrored short opening preserves original extrema tokens and full union', `
var OpeningRange state = OpeningRange.new()
var int sign = 0
var float unionLow = na
var float unionHigh = na
var int olderToken = 0
Candidate c = f_opening_step(state, ${start}, time, time_close, open, high, low, close, 2, -1, ${start}, false)
if not na(c)
    sign := c.sign
    unionLow := c.regionLow
    unionHigh := c.regionHigh
    olderToken := c.highFormed == ${start+300000} ? 1 : 0
plot(sign, "sign")
plot(unionLow, "low")
plot(unionHigh, "high")
plot(olderToken, "original")
`, {sign:-1,low:93,high:102,original:1}, shortBars);
    for (const [name,observed,gapped,data] of [
        ['stale completed H1 cannot accept first break',start-3600000,'false',openingBars],
        ['future H1 cannot accept first break',start+3600000,'false',openingBars],
        ['gap during collection consumes opening range',start,'bar_index == 1',openingBars],
        ['break at 90-minute closing boundary is expired',start+3600000,'false',
            [...openingBars.slice(0,3),...Array.from({length:15},(_,i)=>({
                ...openingBars[2],openTime:start+(i+3)*300000,closeTime:start+(i+4)*300000,
                open:i===14?103:102,high:i===14?107:104,low:100,close:i===14?106:103,
            }))]],
    ]) {
        await run(name, `
var OpeningRange state = OpeningRange.new()
var int count = 0
Candidate c = f_opening_step(state, ${start}, time, time_close, open, high, low, close, 2, 1, ${observed}, ${gapped})
if not na(c)
    count += 1
plot(count, "count")
`,{count:0},data);
    }
    // Compile the complete artifact as well; this is a third-party parse check.
    new Indicator(source).prepare();
    console.log('PASS full Pine artifact transpiles (PineTS, not TradingView)');
    // Full M5/H1 pipeline: 100-hour warmup, one strong opening break, next-open fill.
    // Ordinary candles are too weak to break ranges; no engineered S04 FVG exists.
    const begin = Date.UTC(2026,0,1);
    const fullBars = Array.from({length:(start-begin)/300000+6}, (_,i)=>{
        const value = 100+i*.001;
        return {openTime:begin+i*300000,closeTime:begin+(i+1)*300000,
            open:value,high:value+.15,low:value-.15,close:value+.001,volume:100};
    });
    const signal = fullBars.find(b=>b.openTime===start+900000);
    signal.close=103; signal.high=103.1;
    const hours=[];
    for (let i=0;i<fullBars.length;i+=12) {
        const part=fullBars.slice(i,i+12);
        hours.push({openTime:part[0].openTime,closeTime:part[0].openTime+3600000,
            open:part[0].open,close:part.at(-1).close,
            high:Math.max(...part.map(b=>b.high)),low:Math.min(...part.map(b=>b.low)),volume:1200});
    }
    const provider={
        getMarketData:async(_,tf)=>tf==='5'?fullBars:hours,
        getSymbolInfo:async()=>({tickerid:'NAS100',ticker:'NAS100',prefix:'FIXTURE',
            timezone:'UTC',mintick:.01,minmove:1,pricescale:100,pointvalue:1,type:'index'}),
        configure() {},
    };
    const pine = new PineTS(provider,'NAS100','5');
    // PineTS incorrectly replays the chart-only timeframe guard inside secondary
    // security contexts. Disable that guard for this runtime; all strategy code is exact.
    const fixtureSource = source.replace('if timeframe.period != "5"', 'if false');
    const indicator = new Indicator(fixtureSource+`
plot(array.size(consumedRegions), "Consumed regions")
plot(array.size(positions), "Live positions")
plot(not na(inspect) and inspect.source == "OPENING" ? 1 : 0, "Opening inspected")
`, {inspectHistory:false});
    const result=await pine.run(indicator);
    assert.equal(result.plots['Consumed regions'].data.at(-1).value,1);
    assert.equal(result.plots['Opening inspected'].data.at(-1).value,1);
    const fill=fullBars.find(b=>b.openTime===start+1200000).open+1.52;
    assert.ok(Math.abs(result.plots['Entry'].data.at(-1).value-fill)<1e-9);
    assert.equal(result.plots['Live positions'].data.at(-1).value,1);
    console.log('PASS full M5/H1 pipeline accepts one opening at next open, consumes region, displays fill');
}
main().catch(e=>{ console.error(e.message); process.exitCode=1; });
