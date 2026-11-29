import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import { answerDevices, answerErrors, deviceLabel, deviceNames, emptyLine, groupByCompany, itemDescription, itemPageTitle, joinTitles, notCoveredLineTitles, onDevice, rowLabel, unknownDeviceErrors, type AnswerLine, type DeviceId } from './curatedList';

const ALL: DeviceId[] = ['ios', 'android', 'mac', 'windows', 'linux'];
const line = (part: string, devices: DeviceId[], answer: AnswerLine['answer']): AnswerLine => ({ part, devices, answer, note: 'n' });

// The shape of Copilot in Microsoft 365 apps: apps with a switch on computers only, Outlook with one everywhere it runs.
const m365 = [
  line('Apps', ['windows', 'mac'], 'off'),
  line('Apps', ['ios', 'android'], 'none'),
  line('Outlook', ['ios', 'android', 'mac', 'windows'], 'off'),
  line('Apps on the web', ALL, 'none'),
];

describe('deviceLabel', () => {
  test('one value gives that value', () => {
    assert.equal(deviceLabel([line('A', ALL, 'hide')], 'mac'), 'hide');
    assert.equal(deviceLabel([line('A', ['ios'], 'off'), line('B', ['ios'], 'off')], 'ios'), 'off');
  });

  test('some off and some not gives some', () => {
    assert.equal(deviceLabel(m365, 'ios'), 'some');
    assert.equal(deviceLabel([line('A', ['ios'], 'off'), line('B', ['ios'], 'hide')], 'ios'), 'some');
  });

  test('hide and none with no off gives hidesome', () => {
    assert.equal(deviceLabel([line('A', ['mac'], 'hide'), line('B', ['mac'], 'none')], 'mac'), 'hidesome');
  });

  test('a device with no lines has no label', () => {
    assert.equal(deviceLabel([line('A', ['windows'], 'off')], 'ios'), undefined);
  });

  test('only the chosen device\'s lines count', () => {
    assert.equal(deviceLabel(m365, 'linux'), 'none');
  });
});

describe('rowLabel', () => {
  test('with a device chosen, it is that device\'s label', () => {
    assert.equal(rowLabel(m365, 'windows'), 'some');
    assert.equal(rowLabel(m365, 'linux'), 'none');
  });

  test('with no device chosen, devices that differ give depends', () => {
    assert.equal(rowLabel(m365), 'depends');
  });

  test('with no device chosen, devices that agree give their label', () => {
    assert.equal(rowLabel([line('A', ALL, 'hide')]), 'hide');
    assert.equal(rowLabel([line('A', ['windows'], 'off'), line('B', ['windows'], 'hide')]), 'some');
  });

  test('a part with no name counts the same', () => {
    assert.equal(rowLabel([{ devices: ['ios', 'mac'], answer: 'hide', note: 'n' }]), 'hide');
  });
});

describe('answerErrors', () => {
  test('accepts one line per part and device', () => {
    assert.deepEqual(answerErrors('x', m365), []);
  });

  test('names a part with two lines for one device', () => {
    assert.deepEqual(answerErrors('x', [line('A', ['ios', 'mac'], 'off'), line('A', ['mac'], 'none')]),
      ['x: part "A" has two lines for mac']);
  });

  test('names an unnamed answer listed twice', () => {
    const plain = (devices: DeviceId[]): AnswerLine => ({ devices, answer: 'hide', note: 'n' });
    assert.deepEqual(answerErrors('x', [plain(['ios']), plain(['ios'])]), ['x: the answer has two lines for ios']);
  });

  test('one device listed twice in a line is a repeat', () => {
    assert.deepEqual(answerErrors('x', [line('A', ['ios', 'ios'], 'off')]), ['x: part "A" has two lines for ios']);
  });
});

describe('the device filter', () => {
  const items = [
    { slug: 'm365', devices: answerDevices(m365) },
    { slug: 'win', devices: answerDevices([line('Taskbar', ['windows'], 'off')]) },
  ];

  test('leaves out an item that does not list the device', () => {
    assert.deepEqual(onDevice(items, 'ios').map((i) => i.slug), ['m365']);
    assert.deepEqual(onDevice(items, 'windows').map((i) => i.slug), ['m365', 'win']);
  });

  test('keeps every item with no device chosen', () => {
    assert.equal(onDevice(items).length, 2);
  });

  test('an item is on each device its lines list, in display order', () => {
    assert.deepEqual(answerDevices([line('A', ['linux', 'ios'], 'off'), line('B', ['ios'], 'none')]), ['ios', 'linux']);
  });
});

test('deviceNames names every device once a line lists them all', () => {
  const labels = [{ id: 'ios' as DeviceId, label: 'iPhone/iPad' }, { id: 'mac' as DeviceId, label: 'Mac' }];
  assert.equal(deviceNames(['mac', 'ios'], labels), 'Every device');
  assert.equal(deviceNames(['mac'], labels), 'Mac');
  assert.equal(deviceNames(['mac', 'linux'], labels), 'Mac, linux');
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

test('itemDescription leads with the answer label', () => {
  const lines: AnswerLine[] = [{ devices: ['ios', 'mac'], answer: 'hide', note: 'n' }];
  assert.equal(itemDescription('Meta AI', lines, 'You can also opt out.'), "Meta AI: Can't turn off, can hide. You can also opt out.");
  assert.equal(itemDescription('X', [], 'Only the summary.'), 'Only the summary.');
});

describe('emptyLine', () => {
  test('a search that a guide matches off the chosen device says so', () => {
    assert.equal(emptyLine({ query: 'Copilot', device: 'Linux', planned: [], offDevice: true }), 'No Linux guide matches "Copilot".');
    assert.equal(emptyLine({ query: 'Copilot', device: 'Linux', planned: ['Copilot Pro'], offDevice: true }), 'No Linux guide matches "Copilot".');
  });
  test('a search with no guide match names planned titles, or says none matches', () => {
    assert.equal(emptyLine({ query: 'gem', device: 'Mac', planned: ['Gemini'], offDevice: false }), 'Gemini is not covered yet.');
    assert.equal(emptyLine({ query: 'a', planned: ['A', 'B', 'C'], offDevice: false }), 'A, B, and C are not covered yet.');
    assert.equal(emptyLine({ query: 'zz', planned: [], offDevice: false }), 'No guide matches "zz" yet.');
  });
  test('a device with no guides and no search', () => {
    assert.equal(emptyLine({ query: '', device: 'Linux', planned: [], offDevice: false }), 'No guides for Linux yet.');
  });
});

test('joinTitles puts "and" before the last title', () => {
  assert.equal(joinTitles(['A']), 'A');
  assert.equal(joinTitles(['A', 'B']), 'A and B');
  assert.equal(joinTitles(['A', 'B', 'C']), 'A, B, and C');
});

describe('notCoveredLineTitles', () => {
  test('splits whole titles, decoding entities', () => {
    assert.deepEqual(
      notCoveredLineTitles('\n      Not covered yet: Microsoft Copilot, Copilot in Microsoft 365 &amp; Teams, &quot;Q&#39;s&quot;.\n      <a href="#further-reading">Further reading</a> covers more products.'),
      ['Microsoft Copilot', 'Copilot in Microsoft 365 & Teams', '"Q\'s"'],
    );
  });
  test('a title inside a longer one is not named', () => {
    assert.ok(!notCoveredLineTitles('Not covered yet: Copilot in Microsoft 365 apps.').includes('Copilot'));
  });
  test('a line without further reading, and no line', () => {
    assert.deepEqual(notCoveredLineTitles('Not covered yet: Meta AI.'), ['Meta AI']);
    assert.deepEqual(notCoveredLineTitles(''), []);
  });
});

test('unknownDeviceErrors names a device the page has no button for', () => {
  assert.deepEqual(unknownDeviceErrors('x', [line('A', ['mac', 'linux'], 'off')], ['mac', 'ios']), ['x: answers list linux, which the resource page\'s devices do not name']);
  assert.deepEqual(unknownDeviceErrors('x', [line('A', ['mac'], 'off')], ['mac', 'ios']), []);
});
