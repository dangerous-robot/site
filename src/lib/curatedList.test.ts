import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import { groupByCompany, itemDevices, itemPageTitle, stepGroupErrors } from './curatedList';

describe('stepGroupErrors', () => {
  const g = (...h: string[]) => h.map((heading) => ({ heading }));

  test('accepts an exact match', () => {
    assert.deepEqual(stepGroupErrors('x', ['A', 'B'], g('A', 'B')), []);
  });

  test('names a heading with no group', () => {
    assert.deepEqual(stepGroupErrors('x', ['A', 'B'], g('A')), ['x: heading "B" has no step group']);
  });

  test('names a group with no heading', () => {
    assert.deepEqual(stepGroupErrors('x', ['A'], g('A', 'C')), ['x: step group "C" matches no ### heading']);
  });

  test('rejects groups out of order', () => {
    assert.deepEqual(stepGroupErrors('x', ['A', 'B'], g('B', 'A')), ["x: step groups are not in the body's heading order"]);
  });
});

test('itemDevices is the union in display order', () => {
  assert.deepEqual(itemDevices([{ devices: ['web', 'ios'] }, { devices: ['ios'] }]), ['ios', 'web']);
});

test('itemPageTitle fills the template', () => {
  assert.equal(itemPageTitle('Can I turn off {title}?', 'Meta AI'), 'Can I turn off Meta AI?');
});

test('groupByCompany orders companies by their first item', () => {
  const items = [
    { company: 'Microsoft', order: 3, id: 'c' },
    { company: 'Meta', order: 1, id: 'a' },
    { company: 'Microsoft', order: 2, id: 'b' },
  ];
  assert.deepEqual(
    groupByCompany(items).map((g) => [g.company, g.items.map((i) => i.id)]),
    [['Meta', ['a']], ['Microsoft', ['b', 'c']]],
  );
});

test('stepGroupErrors matches a curly apostrophe to a straight one', () => {
  assert.deepEqual(stepGroupErrors('x', ['Google’s Web'], [{ heading: "Google's Web" }]), []);
});

test('stepGroupErrors reports a repeated group instead of throwing', () => {
  assert.deepEqual(stepGroupErrors('x', ['A'], [{ heading: 'A' }, { heading: 'A' }]), ['x: 2 step group(s) for 1 ### heading(s)']);
});

test('stepGroupErrors reports a repeated heading with one group', () => {
  assert.deepEqual(stepGroupErrors('x', ['A', 'A'], [{ heading: 'A' }]), ['x: 1 step group(s) for 2 ### heading(s)']);
});
