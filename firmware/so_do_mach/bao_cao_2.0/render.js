const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ deviceScaleFactor: 3 });
  const d = __dirname + '/out/';
  await p.goto('file://' + d + 'formal.html'); await p.evaluate(() => document.fonts.ready);
  await p.pdf({ path: d + 'TussiCount_2.0_So_do_nguyen_ly_va_bang_ket_noi.pdf', format: 'A4', printBackground: true, preferCSSPageSize: true });
  const ten = {h1:'Hinh_1_So_do_TC-01', h2:'Hinh_2_So_do_TC-02', h3:'Hinh_3_So_do_TussiPod-5', b1:'Bang_1_Ket_noi_TC-01_TC-02', b2:'Bang_2_Ket_noi_TussiPod-5'};
  await p.setViewportSize({ width: 620, height: 900 });
  for (const k of Object.keys(ten)) {
    await p.goto('file://' + d + k + '.html'); await p.evaluate(() => document.fonts.ready);
    const el = await p.$('.don'); await el.screenshot({ path: d + ten[k] + '.png' });
  }
  await b.close();
})();
