import { expect, test } from '@playwright/test';
import { observeExportNetwork } from './fixtures/export-network';

test('Export network observer records a cross-origin application request even when its destination is intercepted', async ({ context, page, baseURL }) => {
  const network = observeExportNetwork(page, baseURL!);
  const fixture = new URL('/export-network-fixture', baseURL);
  await context.route(fixture.href, route => route.fulfill({ contentType: 'text/html', body: '<!doctype html><title>Export observer control</title>' }));
  const probe = 'https://export-observer.invalid/control';
  await context.route(probe, route => route.abort());
  await page.goto(fixture.href);
  await page.evaluate(url => fetch(url).catch(() => undefined), probe);
  expect(network.externalRequests).toEqual(['https://export-observer.invalid']);
});
