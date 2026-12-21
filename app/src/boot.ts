// Entry point of the installed app. The installer ships Electron plus one copy of our code;
// newer copies ("bundles") land in <userData>/code/<version>/ (see update.ts). Start the newest
// one, and go back to the installed copy if a bundle fails to start.
// Only changes here, or a new Electron, need a full `npm run release`.
import { app } from 'electron';
import fs from 'node:fs';
import path from 'node:path';

const MAX_TRIES = 3; // starts in a row that never reached bootOk()
const dir = path.join(app.getPath('userData'), 'code');
const stateFile = path.join(dir, 'state.json');

interface State {
  version: string;
  tries: number;
}

const newer = (a: string, b: string) => a.localeCompare(b, undefined, { numeric: true }) > 0;
const save = (s: State) => fs.writeFileSync(stateFile, JSON.stringify(s));

function start(): void {
  let state: State | null = null;
  try {
    state = JSON.parse(fs.readFileSync(stateFile, 'utf8')) as State;
  } catch {}
  if (state && newer(state.version, app.getVersion()) && state.tries < MAX_TRIES) {
    const current = state;
    save({ ...current, tries: current.tries + 1 });
    globalThis.bootOk = () => save({ ...current, tries: 0 });
    try {
      require(path.join(dir, current.version, 'out', 'main.js'));
      return;
    } catch (e) {
      console.error(`bundle ${current.version} failed to start:`, e);
      save({ ...current, tries: MAX_TRIES });
      // It may have half started: begin again from a clean process, on the installed copy.
      app.relaunch();
      return app.exit();
    }
  }
  require('./main.js');
}

start();
