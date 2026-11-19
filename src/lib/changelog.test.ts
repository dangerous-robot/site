import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { changelogProblems } from './changelog';
import { researchClaims } from './matrixTestFixtures';
import { SITE_VERSION } from './version';

const groups = '### Site\n\nNo changes.\n\n### Research pipeline\n\nNo changes.\n\n### Research content\n\nNo changes.\n\n';
const claims = new Map([['a/live', 'published'], ['a/old', 'archived'], ['a/wip', 'draft']]);

describe('changelogProblems', () => {
  test('accepts an Unreleased section for the next version above the current release', () => {
    const text = `# Changelog\n\n## Unreleased (version 1.0.0-beta.2)\n\n${groups}## Version 1.0.0-beta.1 (October 4, 2026)\n\n${groups}`;
    assert.deepEqual(changelogProblems(text, '1.0.0-beta.1', claims), []);
  });

  test('accepts a top section named for the current version', () => {
    assert.deepEqual(changelogProblems(`## Version 1.0.0-beta.2 (November 1, 2026)\n\n${groups}`, '1.0.0-beta.2', claims), []);
  });

  test('flags an Unreleased section left unrenamed after the version bump', () => {
    const [problem] = changelogProblems(`## Unreleased (version 1.0.0-beta.2)\n\n${groups}`, '1.0.0-beta.2', claims);
    assert.match(problem, /rename it to "Version 1.0.0-beta.2/);
  });

  test('flags a top section for another version', () => {
    const [problem] = changelogProblems(`## Version 1.0.0-beta.1 (October 4, 2026)\n\n${groups}`, '1.0.0-beta.2', claims);
    assert.match(problem, /neither/);
  });

  test('flags a missing or out-of-order group', () => {
    const text = '## Version 1.0.0-beta.1 (October 4, 2026)\n\n### Research content\n\nx\n\n### Site\n\nx\n';
    const [problem] = changelogProblems(text, '1.0.0-beta.1', claims);
    assert.match(problem, /groups are \[Research content, Site\]/);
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
