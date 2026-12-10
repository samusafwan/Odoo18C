/** @odoo-module **/
import { expect, test } from "@odoo/hoot";
import { animationFrame } from "@odoo/hoot-mock";
import { contains, defineModels, fields, models, mountView, onRpc } from "@web/../tests/web_test_helpers";
import "@ss_sales_core/price_history";

class Company extends models.Model { _records = [{ id: 1, display_name: "Company" }]; }
class Product extends models.Model { _records = [{ id: 1, display_name: "Item" }]; }
class Line extends models.Model {
    order_id = fields.Many2one({ relation: "order" });
    product_id = fields.Many2one({ relation: "product" });
    company_id = fields.Many2one({ relation: "company" });
    quantity = fields.Float();
    ss_history_button = fields.Boolean();
}
class Order extends models.Model {
    company_id = fields.Many2one({ relation: "company" });
    line_ids = fields.One2many({ relation: "line", relation_field: "order_id" });
}
defineModels([Company, Product, Line, Order]);

test("history opens over a new unsaved document and line without saving or losing edits", async () => {
    onRpc("web_save", () => { throw new Error("History must never save the document"); });
    onRpc("get_history", ({ kwargs }) => {
        expect(kwargs.product_id).toBe(1);
        expect(kwargs.company_id).toBe(1);
        expect.step("history");
        return { rows: [], has_more: false };
    });
    const view = await mountView({
        resModel: "order", type: "form",
        context: { default_company_id: 1, default_line_ids: [[0, 0, { product_id: 1, company_id: 1, quantity: 7 }]] },
        arch: `<form><field name="company_id"/><field name="line_ids"><list editable="bottom"><field name="product_id"/><field name="company_id" column_invisible="1"/><field name="quantity"/><field name="ss_history_button" widget="ss_price_history" readonly="1"/></list></field></form>`,
    });
    expect(view.model.root.resId).toBe(false);
    await contains(".o_field_ss_price_history button").click();
    await animationFrame();
    expect(".modal").toHaveCount(1);
    expect.verifySteps(["history"]);
    await contains(".modal-footer button").click();
    expect(view.model.root.resId).toBe(false);
    expect(view.model.root.data.line_ids.records[0].data.quantity).toBe(7);
    expect(view.model.root.data.line_ids.records[0].resId).toBe(false);
});
