"""貸出編集のクリック処理と保存時の機番をDBなしで検証する。"""
import shutil
import subprocess
import unittest

from app.webview.frontend_controller import SCRIPT as CONTROLLER_SCRIPT
from app.webview.frontend_events import SCRIPT as EVENTS_SCRIPT
from app.webview.frontend_render import SCRIPT as RENDER_SCRIPT

NODE = shutil.which("node")


@unittest.skipUnless(NODE, "貸出編集のJavaScriptテストにはNode.jsが必要です。")
class LendingEditTests(unittest.TestCase):
    def test_picker_click_preserves_editor_and_changed_machine_is_saved(self):
        harness = r"""
const assert = require('node:assert/strict');
class HTMLElement {
  constructor(dataset = {}, value = '') { this.dataset = dataset; this.value = value; }
  matches(selector) { return selector === '[data-modal-backdrop]' && this.backdrop; }
  closest(selector) { return selector === '[data-action]' ? this.actionTarget : null; }
}
class HTMLInputElement extends HTMLElement {}
const listeners = {};
const prefix = new HTMLElement({screen:'loanEdit', field:'prefix'}, 'A');
const suffix = new HTMLElement({screen:'loanEdit', field:'suffix'}, '1');
prefix.id = 'loan-edit-machine-prefix';
suffix.id = 'loan-edit-machine-suffix';
const controls = {
  [prefix.id]: prefix,
  [suffix.id]: suffix,
  'loan-edit-machine': {},
  'loan-edit-date': {value:'2026-12-04'},
  'loan-edit-staff': {value:'3'},
  'loan-edit-size': {value:'1.170'},
};
const document = {
  addEventListener(name, fn) { (listeners[name] ??= []).push(fn); },
  getElementById(id) { return controls[id]; },
};
const window = {addEventListener() {}};
const syncCurrentDate = () => {};
"""
        scenario = r"""
renderModal = renderApp = setBusy = clearBusy = () => {};
confirmDialog = async () => true;
toast = (title, message) => { if (title === '処理失敗') throw Error(message); };
let saved;
invokeApi = async (name, payload) => {
  assert.equal(name, 'update_loan');
  saved = payload;
};
state.numberMachinePrefix = '番号';
state.lending.loans = [{loan_id:12, machine_code:'A-1', staff_id:3}];
state.lending.staffMembers = [{staff_id:3, name:'担当者'}];
state.lending.selectedLoanId = 12;
(async () => {
  await openLoanEditModal();
  const backdrop = new HTMLElement({action:'close-modal'});
  backdrop.backdrop = true;
  if (state.modal.html.includes('modal-backdrop" data-action="close-modal"')) {
    prefix.actionTarget = backdrop;
  }
  await listeners.click[0]({target:prefix});
  assert(state.modal, '機番欄のクリックで貸出編集が閉じた');
  const change = (control, value) => {
    control.value = value;
    listeners.change[0]({target:control});
  };
  change(prefix, '番号');
  assert.equal(suffix.disabled, true);
  assert.equal(suffix.value, '');
  change(prefix, 'B');
  assert.equal(suffix.disabled, false);
  change(suffix, '2');
  assert.equal(controls['loan-edit-machine'].textContent, 'B-2');
  const save = new HTMLElement({action:'loan-save', loanId:'12'});
  save.actionTarget = save;
  await listeners.click[0]({target:save});
  assert.deepEqual(saved, {loan_id:12, lent_on:'2026-12-04', machine_code:'B-2', staff_id:'3', size:'1.170'});
  assert.equal(state.lending.loans[0].machine_code, 'B-2');
  assert.equal(state.modal, null);
  await openLoanEditModal();
  await listeners.click[0]({target:backdrop});
  assert.equal(state.modal, null);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
        result = subprocess.run(
            [NODE, "-"],
            input=harness + RENDER_SCRIPT + CONTROLLER_SCRIPT + EVENTS_SCRIPT + scenario,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
