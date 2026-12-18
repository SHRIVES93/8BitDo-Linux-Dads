// Browser standard gamepad indices. Codes 16–19 represent right-stick directions,
// never the browser's Home button. The host translates these to Linux xpad inputs.
export const inputNames: Record<number, string> = {
  0: 'A',
  1: 'B',
  2: 'X',
  3: 'Y',
  4: 'LB',
  5: 'RB',
  6: 'LT',
  7: 'RT',
  8: 'Back',
  9: 'Start',
  10: 'Left stick click',
  11: 'Right stick click',
  16: 'Right stick left',
  17: 'Right stick right',
  18: 'Right stick up',
  19: 'Right stick down',
};

const xbox = /\b(?:vendor: 045e product: 028e|045e-028e)\b/i;

function signals(pad: Gamepad) {
  const active: number[] = [];
  pad.buttons.forEach((button, index) => {
    if (button.pressed || button.value > 0.5) active.push(index < 12 ? index : -1);
  });
  pad.axes.forEach((value, index) => {
    if (Math.abs(value) > 0.65) {
      active.push(index === 2 || index === 3 ? 16 + (index - 2) * 2 + Number(value > 0) : -1);
    }
  });
  return active;
}

/** Accept a single press only after a neutral frame on each side of it. */
export class N64Reader {
  private pending: number | null = null;
  private armed = false;
  private padIndex?: number;
  private retry = false;
  hint = '';

  private block(reason: string, retry = false) {
    this.armed = false;
    this.pending = null;
    this.hint = reason;
    this.retry = retry;
  }

  sample(pads: (Gamepad | null)[], taken: number[]): number | undefined {
    const connected = pads.filter((pad) => pad?.connected);
    const pad = connected[0];
    if (!pad) {
      this.block('Tap a button and release it so the browser can see the controller.');
    } else if (connected.length !== 1) {
      this.block('Disconnect other controllers and try again.');
    } else if (pad.mapping !== 'standard' || !xbox.test(pad.id)) {
      this.block(
        'Use the 8BitDo adapter in XInput mode. The browser must identify it as 045e:028e with standard controls.',
      );
    } else if (this.padIndex !== undefined && this.padIndex !== pad.index) {
      this.block('The controller changed. Start over with one adapter.');
    } else {
      this.padIndex = pad.index;
      const active = signals(pad);
      const code = active[0];
      if (code === undefined) {
        this.armed = true;
        if (this.pending !== null) {
          const result = this.pending;
          this.pending = null;
          this.hint = '';
          return result;
        }
        if (!this.retry) this.hint = '';
      } else if (!this.armed) {
        if (!this.retry) this.hint = 'Release all controls first.';
      } else if (active.length > 1 || (this.pending !== null && code !== this.pending)) {
        this.block('Try again with just one button. Release it fully before the next press.', true);
      } else if (code < 0) {
        this.block('Try again without moving the left stick or pressing the D-pad or Home.', true);
      } else if (taken.includes(code)) {
        this.block(
          'Try again. ' +
            inputNames[code] +
            ' is already assigned. Undo the earlier press if needed.',
          true,
        );
      } else {
        this.retry = false;
        this.pending = code;
        this.hint = 'Release to record ' + inputNames[code] + '.';
      }
    }
    return undefined;
  }
}
