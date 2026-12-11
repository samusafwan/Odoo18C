// Run without Odoo: node --test sales_core/tests/test_price_history_widget.cjs
// These checks isolate widget logic. Odoo DOM tests live in static/tests/.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

test("history uses a schema-supported list class instead of no_open", () => {
    const xml = fs.readFileSync(path.join(__dirname, "../views/history.xml"), "utf8");
    const list = xml.match(/<list\b[^>]*>/)[0];
    assert.doesNotMatch(list, /\bno_open\s*=/);
    assert.match(list, /js_class="sc_price_history_list"/);
});

test("history list ignores row opening without saving or navigating", async () => {
    let source = fs.readFileSync(path.join(__dirname, "../static/src/fields/price_history_list.js"), "utf8")
        .replace(/^import .*;\r?\n/gm, "")
        .replace("export class SalesCorePriceHistoryListController", "class SalesCorePriceHistoryListController");
    source += "\nglobalThis.Controller = SalesCorePriceHistoryListController;";
    const sandbox = {
        ListController: class { openRecord() { throw new Error("Must not open records"); } },
        listView: {}, registry: { category: () => ({ add() {} }) },
    };
    vm.runInNewContext(source, sandbox);
    await new sandbox.Controller().openRecord({ save() { throw new Error("Must not save"); } });
});

test("the saved history action opens as a popup when called directly", () => {
    const xml = fs.readFileSync(path.join(__dirname, "../views/history.xml"), "utf8");
    const record = xml.match(/<record\b[^>]*id="action_price_history"[^>]*>([\s\S]*?)<\/record>/);
    assert.ok(record, "The history action must be declared");
    assert.match(record[1], /<field\s+name="target"\s*>\s*new\s*<\/field>/,
        "The saved action must request a dialog, including menu/legacy action entry points");
});

function fixture(displayType = false) {
    const calls = [];
    const actions = [];
    const services = {
        orm: { call: async (...args) => {
            calls.push(args);
            return { type: "ir.actions.act_window", target: "current" };
        } },
        action: { doAction: async action => { actions.push(action); } },
    };
    let source = fs.readFileSync(path.join(__dirname, "../static/src/fields/price_history.js"), "utf8")
        .replace(/^import .*;\r?\n/gm, "")
        .replace("export class SalesCorePriceHistory", "class SalesCorePriceHistory");
    source += "\nglobalThis.Widget = SalesCorePriceHistory;";
    const sandbox = {
        Component: class {}, useState: value => value, standardFieldProps: {},
        useService: name => services[name],
        registry: { category: () => ({ add() {} }) },
    };
    vm.runInNewContext(source, sandbox);
    const widget = new sandbox.Widget();
    widget.props = {
        name: "sc_price_history", readonly: true,
        record: {
            resId: false, isDirty: true,
            data: { product_id: [41, "Item"], display_type: displayType, sc_adjustment_kind: false },
            save() { throw new Error("History must not save the document"); },
            update() { throw new Error("History must not update the document"); },
        },
    };
    widget.setup();
    return { widget, calls, actions, services };
}

for (const type of [false, "product"]) {
    test(`unsaved ${type || "sale"} line opens a popup without saving`, async () => {
        const { widget, calls, actions } = fixture(type);
        await widget.openHistory();
        assert.equal(calls.length, 1);
        assert.equal(calls[0][0], "account.move.line");
        assert.equal(calls[0][1], "sc_get_price_history_action");
        assert.equal(calls[0][2][0], 41);
        assert.equal(actions[0].target, "new");
        assert.equal(widget.props.record.resId, false);
        assert.equal(widget.props.record.isDirty, true);
        assert.equal(widget.state.loading, false);
    });
}

test("uses the changed product before the row has been saved", async () => {
    const { widget, calls } = fixture();
    widget.props.record.data.product_id = [82, "Changed item"];
    await widget.openHistory();
    assert.equal(calls[0][2][0], 82);
});

test("missing products, sections and adjustment lines do not send requests", async () => {
    const { widget, calls } = fixture();
    for (const product of [false, [false, "New product"], [0, "Invalid"], ["41", "Invalid"]]) {
        widget.props.record.data.product_id = product;
        await widget.openHistory();
    }
    widget.props.record.data.product_id = [41, "Item"];
    for (const kind of ["discount", "roundoff"]) {
        widget.props.record.data.sc_adjustment_kind = kind;
        await widget.openHistory();
    }
    widget.props.record.data.sc_adjustment_kind = false;
    for (const type of ["line_section", "line_note"]) {
        widget.props.record.data.display_type = type;
        await widget.openHistory();
    }
    assert.equal(calls.length, 0);
});

test("repeated clicks do not open duplicate dialogs during the request", async () => {
    const { widget, services, actions } = fixture();
    let resolve;
    let count = 0;
    services.orm.call = () => {
        count++;
        return new Promise(done => { resolve = done; });
    };
    const pending = widget.openHistory();
    await widget.openHistory();
    assert.equal(count, 1);
    resolve({ type: "ir.actions.act_window", target: "new" });
    await pending;
    assert.equal(actions.length, 1);
    assert.equal(widget.state.loading, false);
});

test("an access failure releases the button and leaves edits untouched", async () => {
    const { widget, services, actions } = fixture();
    services.orm.call = async () => { throw new Error("Access denied"); };
    await assert.rejects(widget.openHistory(), /Access denied/);
    assert.equal(widget.state.loading, false);
    assert.equal(actions.length, 0);
    assert.equal(widget.props.record.isDirty, true);
});
