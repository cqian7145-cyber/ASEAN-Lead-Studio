const fs = require("node:fs"),
  path = require("node:path"),
  assert = require("node:assert/strict"),
  vm = require("node:vm");
const code = fs.readFileSync(
  path.join(__dirname, "../static/logic.js"),
  "utf8",
);
vm.runInNewContext(
  code +
    `
assert.equal(plan('马来西亚吉隆坡美甲用品批发商').city,'吉隆坡');
assert.equal(plan('pemborong alat kuku Kuala Lumpur').type,'批发商');
assert.equal(plan('咖啡馆 新加坡').industry,'餐饮包装');
assert.equal(detect('new branch'),'连锁扩张');
assert.equal(detect('邀请参展'),'行业展会');
assert.equal(detect('request for quotation'),'采购公告');
assert.equal(contacts('call +65 6123 4567 / info@x.example').email,'info@x.example');
assert.equal(contacts('https://wa.me/60123456789').whatsapp,'+60123456789');
assert.equal(contacts('nothing').phone,'');
assert.equal(dup([{name:'A',id:1,website:'https://www.a.my'}],{id:2,name:'B',website:'https://a.my/contact'}).name,'A');
assert.equal(parseInquiry('1,500 pcs by May 9').qty,'1500');
assert.equal(parseInquiry('500 buah sebelum 20 Mei 2027').qty,'500');
assert.equal(csvParse('name,country\\n"Hi, Ltd",SG')[0].name,'Hi, Ltd');
assert.equal(csvCell('=2+2')[1],"'");
assert.equal(safeUrl('javascript:alert(1)'),'');
const o={qty:100,unit:20,freight:8,other:3,price:48,fx:1};
assert.equal(calc(o).profit,1700);
assert.equal(calc(o).margin.toFixed(1),'35.4');
assert.equal(calc({...o,moq:200}).profit,-300);
assert.equal(calc({...o,price:10,fx:5,fee:2,buffer:1,fixed:100,duty:50}).profit,1600);
assert.throws(()=>calc({...o,qty:0}));
assert.throws(()=>calc({...o,fee:99,buffer:1}));
assert.equal(parts({eventDate:day(-50)})[4],7);
assert.equal(parts({eventDate:''})[4],0);
assert.equal(parts({eventDate:day(20)})[4],0);
console.log('24 logic checks passed');
`,
  { assert, console, URL },
);
