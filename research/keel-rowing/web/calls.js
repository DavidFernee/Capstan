// Keel rowing, the page: what a coxswain calls, and when. Every call hangs on the stroke that lib/stroke worked out: the first word just before the blades go in, the second as the hands go away.
// The words are ours, of the kind coxswains use. Spoken aloud they are in whatever voice the visitor's own device has, the same for megaphone and headset, and only once asked for.
const EVERY = [['Catch!', 'Send'], ['Catch!', 'and long'], ['Legs!', 'Easy up the slide'], ['Legs!', 'Together'], ['In!', 'Hands away'], ['Drive!', 'Sit tall']], DRILLS = { arms: ['Draw!', 'Arms only'], body: ['Swing!', 'Arms and body'], half: ['Catch!', 'Half slide'], pause: ['Catch!', 'and pause'], square: ['Catch!', 'Square blades'] };
class Calls {
  constructor(shows) { this.shows = shows; this.by = 'headset'; this.aloud = false; this.can = 'speechSynthesis' in window; this.was = null; this.n = 0; this.next = null; }
  hush() { if (this.can) speechSynthesis.cancel(); }
  call(words, slow) { if (words === this.words && !this.shows.hidden && !/[!]$/.test(words)) return; this.words = words; this.shows.textContent = words; this.shows.hidden = false; if (this.aloud && this.can && slow === 1 && !speechSynthesis.speaking) { const u = new SpeechSynthesisUtterance(words); u.lang = 'en-AU'; u.rate = 1.35; u.pitch = 1.1; speechSynthesis.speak(u); } }
  live(c, slow) {
    if (!c.cox) { this.shows.hidden = true; this.was = null; return; }
    const before = this.was; this.was = { c, state: c.state, t: c.t, want: c.want, now: c.now }; if (!before || before.c !== c) { this.shows.hidden = true; return; }
    if (c.state !== before.state) { this.call(c.state === 'hold' ? 'Easy oar! Hold water!' : c.state === 'spin' ? 'Turning her: one side at a time' : 'Attention. Go!', slow); return; }
    if (c.want !== before.want) this.next = c.want > c.now.rate ? 'Rate up, next stroke' : 'Bring it down, next stroke'; if (c.state !== 'row') return;
    const k = c.now, past = at => before.t < at && c.t >= at, two = DRILLS[c.drill] || EVERY[Math.floor(this.n / 4) % EVERY.length];
    if (past(k.ms - 160)) { this.n++; this.call(two[0], slow); } else if (past(k.drive + 60)) { this.call(this.next || two[1], slow); this.next = null; }
  }
}
