let uidsData = [];
let botLogInterval = null;

function getPanelConfig() {
  const body = document.body;
  return {
    apiKey: body.dataset.apiKey || '',
    baseUrl: body.dataset.baseUrl || '',
  };
}
