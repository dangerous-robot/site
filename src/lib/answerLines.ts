/**
 * Client side of ListAnswers.astro: with a device chosen, its lines go first
 * under "On <device>" and are marked; the rest follow under "On other
 * devices". With none chosen, every line is back in page order, unmarked.
 */
export function placeAnswers(block: HTMLElement, device: string, deviceLabel: string | undefined) {
  const mine = block.querySelector<HTMLElement>('[data-lines="mine"]');
  const other = block.querySelector<HTMLElement>('[data-lines="other"]');
  const mineHead = block.querySelector<HTMLElement>('[data-head="mine"]');
  const otherHead = block.querySelector<HTMLElement>('[data-head="other"]');
  if (!mine || !other || !mineHead || !otherHead) return;
  const lines = Array.from(block.querySelectorAll<HTMLElement>('.answer-line'))
    .sort((a, b) => Number(a.dataset.index) - Number(b.dataset.index));
  let mineCount = 0;
  for (const li of lines) {
    const isMine = !!device && !!deviceLabel && (li.dataset.devices ?? '').split(' ').includes(device);
    li.classList.toggle('is-mine', isMine);
    (isMine ? mine : other).append(li);
    if (isMine) mineCount++;
  }
  const otherCount = lines.length - mineCount;
  mineHead.textContent = mineCount ? `On ${deviceLabel}` : '';
  mineHead.hidden = mine.hidden = mineCount === 0;
  otherHead.hidden = mineCount === 0 || otherCount === 0;
  other.hidden = otherCount === 0;
}
