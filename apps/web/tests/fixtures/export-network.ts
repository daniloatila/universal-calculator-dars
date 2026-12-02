import type { Frame, Page, Request } from '@playwright/test';

// Edge opens a separate privileged page when a file is downloaded.
function isEdgeDownloadUi(request: Request, url: URL, app: Page): boolean {
  if (url.protocol !== 'edge:' || request.serviceWorker()) return false;
  let frame: Frame;
  try {
    frame = request.frame();
  } catch {
    return false;
  }
  if (frame.page() === app || frame !== frame.page().mainFrame()) return false;
  if (frame.url() === 'edge://downloads-hub/') {
    return ['downloads-hub', 'resources', 'fileicon'].includes(url.host);
  }
  return (!frame.url() || frame.url() === 'about:blank') &&
    request.isNavigationRequest() && request.resourceType() === 'document' &&
    url.href === 'edge://downloads-hub/';
}

export function observeExportNetwork(page: Page, baseURL: string) {
  const origin = new URL(baseURL).origin;
  const externalRequests: string[] = [];
  const browserUi: Record<string, number> = {};
  page.context().on('request', request => {
    const url = new URL(request.url());
    if (url.origin === origin && (url.protocol === 'http:' || url.protocol === 'https:')) return;
    // Keep file names, local paths and query strings out of receipts.
    const destination = url.protocol + '//' + url.host;
    if (isEdgeDownloadUi(request, url, page)) {
      browserUi[destination] = (browserUi[destination] ?? 0) + 1;
    } else {
      externalRequests.push(destination);
    }
  });
  return { externalRequests, browserUi };
}
