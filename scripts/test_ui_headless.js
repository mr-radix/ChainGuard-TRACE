/**
 * Headless UI Verification Script for ChainGuard Frontend (index.html & app.js)
 * Tests DOM structure, static text labeling, address validation, and scan submission handler.
 */

const fs = require('fs');
const path = require('path');
const assert = require('assert');

async function runHeadlessUITests() {
  console.log('[test_ui_headless] Starting headless verification of deployment/website/...');

  const htmlPath = path.join(__dirname, '../deployment/website/src/index.html');
  const jsPath = path.join(__dirname, '../deployment/website/src/app.js');

  const htmlContent = fs.readFileSync(htmlPath, 'utf8');
  const jsContent = fs.readFileSync(jsPath, 'utf8');

  // 1. Verify index.html static contract & honest labeling
  console.log('1. Checking index.html form fields and honest framing labels...');
  assert(htmlContent.includes('id="incomeInput"'), 'incomeInput missing in index.html');
  assert(htmlContent.includes('id="loopedInput"'), 'loopedInput missing in index.html');
  assert(htmlContent.includes('id="countInput"'), 'countInput missing in index.html');
  assert(htmlContent.includes('id="lengthInput"'), 'lengthInput missing in index.html');
  assert(htmlContent.includes('id="weightInput"'), 'weightInput missing in index.html');
  assert(htmlContent.includes('id="neighborsInput"'), 'neighborsInput missing in index.html');
  assert(htmlContent.includes('id="addressInput"'), 'addressInput missing in index.html');

  assert(htmlContent.includes('Score from Features'), 'Button must be labeled "Score from Features"');
  assert(htmlContent.includes('Illustrative example, not your address'), 'Static panels must carry illustrative notice');
  assert(htmlContent.includes('perform on-chain address lookup'), 'Notice banner explaining manual features must be present');
  console.log('   ✓ index.html structure and honest labeling verified.');

  const dummyContext = new Proxy({}, {
    get: (target, prop) => {
      if (prop === 'createRadialGradient' || prop === 'createLinearGradient') {
        return () => ({ addColorStop: () => {} });
      }
      return () => {};
    },
    set: () => true
  });

  // 2. Mock DOM environment for app.js testing
  const elements = {};
  function getOrCreateElement(id) {
    if (!elements[id]) {
      elements[id] = {
        id,
        value: '',
        textContent: '',
        innerText: '',
        innerHTML: '',
        style: {},
        classList: {
          classes: new Set(),
          add(c) { this.classes.add(c); },
          remove(c) { this.classes.delete(c); },
          contains(c) { return this.classes.has(c); }
        },
        setAttribute(k, v) { this[k] = v; },
        getAttribute(k) { return this[k]; },
        getContext: () => dummyContext
      };
    }
    return elements[id];
  }

  // Pre-seed known elements
  [
    'addressInput', 'chainSelect', 'modelSelect', 'incomeInput', 'loopedInput',
    'countInput', 'lengthInput', 'weightInput', 'neighborsInput',
    'statusDot', 'statusText', 'riskBadgeContainer', 'probabilityVal',
    'probabilityBar', 'familyVal', 'familyConfidence', 'riskScoreVal',
    'evidenceList', 'explorerBtn'
  ].forEach(getOrCreateElement);

  // Set default values
  elements['chainSelect'].value = 'BTC';
  elements['modelSelect'].value = 'xgboost';
  elements['incomeInput'].value = '1000000';
  elements['loopedInput'].value = '2';
  elements['countInput'].value = '5';
  elements['lengthInput'].value = '10';
  elements['weightInput'].value = '0.5';
  elements['neighborsInput'].value = '8';

  const mockDocument = {
    getElementById: (id) => getOrCreateElement(id),
    querySelector: (selector) => {
      if (selector === 'meta[name="chainguard-api-url"]') {
        return { content: 'http://localhost:8080' };
      }
      return null;
    },
    querySelectorAll: () => [],
    addEventListener: () => {}
  };

  const mockWindow = {
    CHAIN_GUARD_API_URL: null
  };

  // Evaluate app.js logic in sandbox
  const vm = require('vm');
  let lastFetchCall = null;
  let mockFetchResponse = null;

  const sandbox = {
    window: mockWindow,
    document: mockDocument,
    Event: class Event { constructor(type) { this.type = type; } preventDefault() {} },
    fetch: async (url, opts) => {
      lastFetchCall = { url, opts };
      return mockFetchResponse;
    },
    setTimeout: (fn, d) => setTimeout(fn, d),
    console: console,
    parseFloat: parseFloat,
    Number: Number,
    Math: Math,
    encodeURIComponent: encodeURIComponent,
    JSON: JSON
  };

  vm.createContext(sandbox);
  vm.runInContext(jsContent, sandbox);

  // 3. Test API URL resolution
  console.log('2. Testing API Base URL resolution...');
  const resolvedUrl = vm.runInContext('API_BASE_URL', sandbox);
  assert.strictEqual(resolvedUrl, 'http://localhost:8080');
  console.log('   ✓ Resolved API URL: http://localhost:8080');

  // 4. Test Crypto Address Validation function
  console.log('3. Testing isValidCryptoAddress()...');
  assert.strictEqual(sandbox.isValidCryptoAddress('111K8kZAEnJg245r2cM6y9zgJGHZtJPy6', 'BTC'), true);
  assert.strictEqual(sandbox.isValidCryptoAddress('13AM4VW2dhxYgXeQepoHkHSQuy6NgaEb94', 'BTC'), true);
  assert.strictEqual(sandbox.isValidCryptoAddress('1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa', 'BTC'), true);
  assert.strictEqual(sandbox.isValidCryptoAddress('not_an_address', 'BTC'), false);
  assert.strictEqual(sandbox.isValidCryptoAddress('12345', 'BTC'), false);
  assert.strictEqual(sandbox.isValidCryptoAddress('', 'BTC'), false);
  console.log('   ✓ Crypto address validation matches BTC specifications.');

  // 5. Test handleScanSubmit() with unsupported chain
  console.log('4. Testing handleScanSubmit() rejection of unsupported chains...');
  elements['chainSelect'].value = 'ETH';
  sandbox.handleScanSubmit(new sandbox.Event('submit'));
  assert(elements['riskBadgeContainer'].innerHTML.includes('UNSUPPORTED CHAIN'), 'Expected UNSUPPORTED CHAIN badge');
  elements['chainSelect'].value = 'BTC'; // reset
  console.log('   ✓ Unsupported chain rejected cleanly with UI badge.');

  // 6. Test handleScanSubmit() with invalid address
  console.log('5. Testing handleScanSubmit() rejection of invalid address format...');
  elements['addressInput'].value = 'invalid_format_bitcoin_addr';
  sandbox.handleScanSubmit(new sandbox.Event('submit'));
  assert(elements['riskBadgeContainer'].innerHTML.includes('INVALID ADDRESS'), 'Expected INVALID ADDRESS badge');
  console.log('   ✓ Invalid address rejected cleanly with UI badge.');

  // 7. Test handleScanSubmit() with valid optional address and 200 response
  console.log('6. Testing handleScanSubmit() success path (200 OK)...');
  elements['addressInput'].value = '1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa';
  const testSuccessResult = {
    status: 'success',
    risk_assessment: {
      address: '1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa',
      address_used_by_model: false,
      composite_risk_score: 0.12,
      risk_level: 'LOW',
      score_band: 'LOW',
      model_name: 'xgboost',
      model_status: 'legacy_unvalidated',
      score_label: 'Model score (uncalibrated)',
      ransomware_prediction: {
        flagged_by_legacy_model: false,
        raw_score: 0.1234,
        score_band: 'LOW',
        family: null,
        confidence: null
      }
    }
  };

  try {
    sandbox.updateScanUI(testSuccessResult);
  } catch (err) {
    console.error('DIRECT updateScanUI threw:', err);
  }

  mockFetchResponse = {
    ok: true,
    status: 200,
    json: async () => testSuccessResult
  };

  await sandbox.handleScanSubmit(new sandbox.Event('submit'));

  assert(lastFetchCall !== null, 'Fetch was not called');
  assert.strictEqual(lastFetchCall.url, 'http://localhost:8080/predict/risk');
  const sentPayload = JSON.parse(lastFetchCall.opts.body);
  assert.strictEqual(sentPayload.address, '1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa');
  assert.strictEqual(sentPayload.income, 1000000);
  assert.strictEqual(sentPayload.looped, 2);
  assert.strictEqual(sentPayload.count, 5);
  assert.strictEqual(sentPayload.length, 10);
  assert.strictEqual(sentPayload.weight, 0.5);
  assert.strictEqual(sentPayload.neighbors, 8);

  assert.strictEqual(elements['probabilityVal'].textContent, '0.1234');
  assert.strictEqual(elements['familyVal'].textContent, 'N/A (Tabular Binary Classifier)');
  assert(elements['familyConfidence'].textContent.includes('Not evaluated'), 'Confidence must show Not evaluated');
  console.log('   ✓ Form payload and UI updater verified for 200 OK.');

  // 8. Test 422 error response
  console.log('7. Testing handleScanSubmit() handling of 422 Validation Error...');
  mockFetchResponse = {
    ok: false,
    status: 422,
    json: async () => ({
      status: 'error',
      error_code: 'validation_error',
      message: 'Invalid value for feature looped: cannot be negative'
    })
  };
  await sandbox.handleScanSubmit(new sandbox.Event('submit'));
  assert(elements['riskBadgeContainer'].innerHTML.includes('VALIDATION ERROR'), 'Expected VALIDATION ERROR badge');
  console.log('   ✓ 422 HTTP response displays VALIDATION ERROR badge.');

  // 9. Test 503 error response
  console.log('8. Testing handleScanSubmit() handling of 503 Model Unavailable...');
  mockFetchResponse = {
    ok: false,
    status: 503,
    json: async () => ({
      status: 'error',
      error_code: 'model_unavailable',
      message: 'Model is unavailable'
    })
  };
  await sandbox.handleScanSubmit(new sandbox.Event('submit'));
  assert(elements['riskBadgeContainer'].innerHTML.includes('MODEL UNAVAILABLE'), 'Expected MODEL UNAVAILABLE badge');
  console.log('   ✓ 503 HTTP response displays MODEL UNAVAILABLE badge.');

  console.log('\n[test_ui_headless] All 8 headless UI test checks PASSED cleanly.\n');
}

runHeadlessUITests().catch(err => {
  console.error('Test suite failed:', err);
  process.exit(1);
});
