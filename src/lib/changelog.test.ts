import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { changelogProblems } from './changelog';
import { researchClaims } from './matrixTestFixtures';
import { SITE_VERSION } from './version';

const groups = '### Site\n\n- a\n\n### Research pipeline\n\n- b\n\n### Research content\n\n- c\n\n';
const claims = new Map([['a/live', 'published'], ['a/old', 'archived'], ['a/wip', 'draft']]);

describe('changelogProblems', () => {
  test('accepts an undated section for the release in progress', () => {
    const text = `# Changelog\n\n## Version 1.0.0-beta.2\n\n${groups}## Version 1.0.0-beta.1 (October 4, 2026)\n\n${groups}`;
    assert.deepEqual(changelogProblems(text, '1.0.0-beta.1', claims), []);
  });

  test('accepts a dated top section named for the current version', () => {
    assert.deepEqual(changelogProblems(`## Version 1.0.0-beta.2 (November 1, 2026)\n\n${groups}`, '1.0.0-beta.2', claims), []);
  });

  test('flags a current-version section left undated after the version bump', () => {
    const [problem] = changelogProblems(`## Version 1.0.0-beta.2\n\n${groups}`, '1.0.0-beta.2', claims);
    assert.match(problem, /make it "Version 1.0.0-beta.2 \(date\)"/);
  });

  test('flags a dated top section for another version', () => {
    const [problem] = changelogProblems(`## Version 1.0.0-beta.1 (October 4, 2026)\n\n${groups}`, '1.0.0-beta.2', claims);
    assert.match(problem, /has a date but VERSION.md says 1.0.0-beta.2/);
  });

  test('flags a top heading that is not a version', () => {
    const [problem] = changelogProblems(`## Unreleased (version 1.0.0-beta.2)\n\n${groups}`, '1.0.0-beta.1', claims);
    assert.match(problem, /is not "Version <version>"/);
  });

  test('accepts a release that leaves out a group with no entries', () => {
    const text = '## Version 1.0.0-beta.1 (October 4, 2026)\n\n### Site\n\n- x\n\n### Research content\n\n- y\n';
    assert.deepEqual(changelogProblems(text, '1.0.0-beta.1', claims), []);
  });

  test('flags an out-of-order group, an empty group and a release with no group', () => {
    const outOfOrder = '## Version 1.0.0-beta.1 (October 4, 2026)\n\n### Research content\n\n- x\n\n### Site\n\n- x\n';
    assert.match(changelogProblems(outOfOrder, '1.0.0-beta.1', claims)[0], /groups are \[Research content, Site\]/);
    const empty = '## Version 1.0.0-beta.1 (October 4, 2026)\n\n### Site\n\n### Research content\n\n- x\n';
    assert.match(changelogProblems(empty, '1.0.0-beta.1', claims)[0], /group "Site" is empty/);
    assert.match(changelogProblems('## Version 1.0.0-beta.1 (October 4, 2026)\n\ntext\n', '1.0.0-beta.1', claims)[0], /groups are \[\]/);
  });

  test('accepts links to published and archived claims, and flags drafts and unknown claims', () => {
    const links = '- [x](/research/claims/a/live/) [y](/research/claims/a/old/) [z](/research/claims/a/wip/) [w](/research/claims/a/gone/)\n';
    const text = `## Version 1.0.0-beta.1 (October 4, 2026)\n\n${groups}${links}`;
    const problems = changelogProblems(text, '1.0.0-beta.1', claims);
    assert.equal(problems.length, 2);
    assert.match(problems[0], /a\/wip: status draft/);
    assert.match(problems[1], /a\/gone: no such claim/);
  });
});

describe('CHANGELOG.md', () => {
  test('matches the format for the current VERSION.md', () => {
    const status = new Map([...researchClaims()].map(([id, claim]) => [id, claim.status as string]));
    assert.deepEqual(changelogProblems(readFileSync('CHANGELOG.md', 'utf-8'), SITE_VERSION, status), []);
  });
});
