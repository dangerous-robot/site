/** The groups a release in CHANGELOG.md may list, in this order. A group with no entries is left out. */
export const CHANGELOG_GROUPS = ['Site', 'Research pipeline', 'Research content'] as const;

/**
 * Format problems in CHANGELOG.md (format: docs/plans/changelog.md).
 * `version` is VERSION.md's first line; `claimStatus` maps a claim id
 * (`chatgpt/no-training-on-user-data`) to its front matter status.
 */
export function changelogProblems(text: string, version: string, claimStatus: Map<string, string>): string[] {
  const problems: string[] = [];
  const sections = text.split(/^## /m).slice(1);
  if (sections.length === 0) return ['no release sections (## headings)'];

  // The section for the release in progress carries no date; the release commit adds one.
  const top = sections[0].split('\n')[0].trim();
  const heading = top.match(/^Version (\S+)( \(.+\))?$/);
  if (!heading) {
    problems.push(`top section "${top}" is not "Version <version>" or "Version <version> (date)"`);
  } else if (heading[1] === version && !heading[2]) {
    problems.push(`top section "${top}" names the current version with no date; make it "Version ${version} (date)"`);
  } else if (heading[1] !== version && heading[2]) {
    problems.push(`top section "${top}" has a date but VERSION.md says ${version}`);
  }

  for (const section of sections) {
    const name = section.split('\n')[0];
    const parts = section.split(/^### /m).slice(1);
    const groups = parts.map((part) => part.split('\n')[0].trim());
    const expected = CHANGELOG_GROUPS.filter((group) => groups.includes(group));
    if (groups.length === 0 || groups.join('|') !== expected.join('|')) {
      problems.push(`"${name}": groups are [${groups.join(', ')}], expected one or more of [${CHANGELOG_GROUPS.join(', ')}], in that order`);
    }
    for (const part of parts) {
      // A group with nothing to list is left out, not kept as an empty heading.
      if (part.split('\n').slice(1).join('').trim() === '') {
        problems.push(`"${name}": group "${part.split('\n')[0].trim()}" is empty; leave it out`);
      }
    }
  }

  for (const [, id] of text.matchAll(/\]\(\/research\/claims\/([^)#?]+?)\/?\)/g)) {
    const status = claimStatus.get(id);
    if (status !== 'published' && status !== 'archived') {
      problems.push(`link to claim ${id}: ${status === undefined ? 'no such claim' : `status ${status}`}, not built in production`);
    }
  }
  return problems;
}
