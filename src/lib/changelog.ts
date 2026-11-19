/** The three groups every release in CHANGELOG.md lists, in this order. */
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

  const top = sections[0].split('\n')[0];
  const unreleased = top.match(/^Unreleased \(version (\S+)\)$/);
  // An Unreleased heading naming the current version means the release commit
  // bumped VERSION.md without renaming the section.
  if (unreleased && unreleased[1] === version) {
    problems.push(`top section "${top}" names the current version; rename it to "Version ${version} (date)"`);
  } else if (!unreleased && !top.startsWith(`Version ${version} (`)) {
    problems.push(`top section "${top}" is neither "Unreleased (version ...)" nor "Version ${version} (date)"`);
  }

  for (const section of sections) {
    const heading = section.split('\n')[0];
    const groups = [...section.matchAll(/^### (.+)$/gm)].map((m) => m[1].trim());
    if (groups.join('|') !== CHANGELOG_GROUPS.join('|')) {
      problems.push(`"${heading}": groups are [${groups.join(', ')}], expected [${CHANGELOG_GROUPS.join(', ')}]`);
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
