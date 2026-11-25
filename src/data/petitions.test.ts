import assert from 'node:assert/strict';
import { test } from 'node:test';
import { OPEN_PETITIONS, signSite } from './petitions';

test('every listed petition has an https sign page and a check date that has happened', () => {
  const today = new Date().toISOString().slice(0, 10);
  for (const p of OPEN_PETITIONS) {
    assert.equal(new URL(p.url).protocol, 'https:', p.name);
    assert.match(p.checked, /^\d{4}-\d{2}-\d{2}$/, p.name);
    assert.ok(!Number.isNaN(new Date(p.checked).getTime()) && p.checked <= today, `${p.name}: checked ${p.checked}`);
    assert.ok(p.organizer.trim() && p.ask.trim(), p.name);
  }
});

test('no petition is listed twice', () => {
  const urls = OPEN_PETITIONS.map((p) => p.url);
  assert.equal(new Set(urls).size, urls.length);
});

test('signSite drops www and the path', () => {
  assert.equal(signSite('https://www.example.org/sign/here'), 'example.org');
});
