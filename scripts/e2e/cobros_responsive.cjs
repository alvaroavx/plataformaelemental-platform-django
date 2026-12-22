// Recibe HTML de prueba por stdin. Usar únicamente datos sintéticos.
const puppeteer = require('puppeteer');
const fs = require('node:fs');
const assert = require('node:assert/strict');
(async () => {
  const html = fs.readFileSync(0, 'utf8');
  const dir = 'docs/evidencia/cobros-compactos-20261222';
  fs.mkdirSync(dir, {recursive:true});
  const browser = await puppeteer.launch({executablePath:process.env.CHROME_BIN || '/usr/bin/google-chrome'});
  try {
    const page = await browser.newPage();
    await page.setContent(html, {waitUntil:'networkidle0'});
    await page.evaluate(() => document.fonts.ready);
    for (const width of [320,390,768,1280]) {
      await page.setViewport({width,height:850});
      const button = '[aria-controls="registro-pago"]';
      const check = async () => {
        const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
        console.log(width, 'desborde', overflow);
        assert.equal(overflow, 0);
      };
      await check();
      assert(await page.evaluate(() => [...document.querySelectorAll(".cobro-acciones a, [aria-controls=registro-pago]")].every(el => el.offsetHeight <= 34)));
      const box = await page.$('#pagos-profesor');
      await box.screenshot({path:dir+'/'+width+'.png'});
      assert(await page.evaluate(() => document.querySelector('[aria-controls="registro-pago"]').getBoundingClientRect().bottom <= document.querySelector('.cobro-fila').getBoundingClientRect().top));
      await page.click('.cobro-nombre summary');
      await check();
      await page.click('.cobro-nombre summary');
      await page.click(button);
      await page.waitForSelector('#registro-pago.collapse.show',{timeout:2500});
      await check();
      if (width === 390) await (await page.$('#registro-pago')).screenshot({path:dir+'/formulario.png'});
      await page.click(button);
      await page.waitForSelector('#registro-pago.collapse:not(.show)',{timeout:2500});
    }
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode=1; });
