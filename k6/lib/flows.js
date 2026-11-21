// User flows. Each request is tagged with a readable name so results group per page / API call.

import http from 'k6/http';
import { check, group, sleep } from 'k6';
import { think } from './profile.js';

const PIZZA_BODY = JSON.stringify({
  maxCaloriesPerSlice: 1000,
  mustBeVegetarian: false,
  excludedIngredients: [],
  excludedTools: [],
  maxNumberOfToppings: 5,
  minNumberOfToppings: 2,
  customName: '',
});

function anonToken() {
  const chars = 'abcdefghijklmnopqrstuvwxyz0123456789';
  let t = '';
  for (let i = 0; i < 16; i++) t += chars[Math.floor(Math.random() * chars.length)];
  return t;
}

function ok(res, name, text) {
  return check(res, {
    [`${name} status 200`]: (r) => r.status === 200,
    [`${name} body has ${text}`]: (r) => typeof r.body === 'string' && r.body.includes(text),
  });
}

// QuickPizza anonymous visitor: same flow as jmeter/pageload.jmx and stress.jmx.
export function quickpizzaBrowse(base) {
  const auth = { headers: { Authorization: `Token ${anonToken()}`, 'Content-Type': 'application/json' } };
  group('QuickPizza browse', () => {
    ok(http.get(`${base}/`, { tags: { name: 'GET /' } }), 'GET /', 'QuickPizza');
    think(sleep);
    ok(http.get(`${base}/api/config`, { tags: { name: 'GET /api/config' } }), 'config', 'faro_app_name');
    think(sleep);
    ok(http.get(`${base}/api/quotes`, { tags: { name: 'GET /api/quotes' } }), 'quotes', '"quotes"');
    think(sleep);
    ok(http.get(`${base}/api/tools`, { ...auth, tags: { name: 'GET /api/tools' } }), 'tools', '"tools"');
    think(sleep);
    ok(http.post(`${base}/api/pizza`, PIZZA_BODY, { ...auth, tags: { name: 'POST /api/pizza' } }), 'pizza', '"pizza"');
    think(sleep);
  });
}

// eBay shopper: home page → search results → a category page. Public pages only: no login, no cart, no bids.
const KEYWORDS = ['laptop', 'headphones', 'watch', 'camera', 'keyboard', 'sneakers', 'backpack', 'monitor'];

export function ebayBrowse(base) {
  const keyword = KEYWORDS[Math.floor(Math.random() * KEYWORDS.length)];
  group('eBay browse', () => {
    ok(http.get(`${base}/`, { tags: { name: 'GET /' } }), 'home', 'eBay');
    think(sleep);
    ok(http.get(`${base}/sch/i.html?_nkw=${keyword}`, { tags: { name: 'GET /sch/i.html (search)' } }), 'search', 'results');
    think(sleep);
    ok(http.get(`${base}/b/Electronics/bn_7000259124`, { tags: { name: 'GET /b/Electronics' } }), 'category', 'Electronics');
    think(sleep);
  });
}
