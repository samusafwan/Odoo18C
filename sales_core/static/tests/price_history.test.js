/** @odoo-module **/

import { describe, expect, test } from "@odoo/hoot";
import { animationFrame } from "@odoo/hoot-mock";
import {
    contains, defineModels, fields, mockService, models, mountView, onRpc,
} from "@web/../tests/web_test_helpers";
import "@sales_core/fields/price_history";

describe.current.tags("desktop");

class ProductProduct extends models.Model {
    name = fields.Char();
    _records = [{ id: 41, name: "Existing item" }];
}

class SaleOrder extends models.Model {
    name = fields.Char();
    order_line = fields.One2many({ relation: "sale.order.line", relation_field: "order_id" });
}

class SaleOrderLine extends models.Model {
    order_id = fields.Many2one({ relation: "sale.order" });
    product_id = fields.Many2one({ relation: "product.product" });
    display_type = fields.Char();
    sc_adjustment_kind = fields.Char();
    sc_price_history = fields.Boolean();
}

class AccountMove extends models.Model {
    name = fields.Char();
    invoice_line_ids = fields.One2many({ relation: "account.move.line", relation_field: "move_id" });
}

class AccountMoveLine extends models.Model {
    move_id = fields.Many2one({ relation: "account.move" });
    product_id = fields.Many2one({ relation: "product.product" });
    display_type = fields.Char();
    sc_adjustment_kind = fields.Char();
    sc_price_history = fields.Boolean();
}

defineModels([ProductProduct, SaleOrder, SaleOrderLine, AccountMove, AccountMoveLine]);

for (const [resModel, lineField, displayType] of [
    ["sale.order", "order_line", false],
    ["account.move", "invoice_line_ids", "product"],
]) {
    test(`Price History does not save a new ${resModel} or its new line`, async () => {
        onRpc("web_save", () => expect.step("unexpected save"));
        onRpc("account.move.line", "sc_get_price_history_action", ({ args }) => {
            expect(args).toEqual([41]);
            expect.step("read history");
            return { type: "ir.actions.act_window", target: "current" };
        });
        mockService("action", {
            loadState() {},
            doAction(action) {
                expect(action.target).toBe("new");
                expect.step("open popup");
            },
        });
        await mountView({
            resModel, type: "form",
            context: {
                default_name: "Unsaved document",
                [`default_${lineField}`]: [[0, 0, {
                    product_id: 41, display_type: displayType,
                }]],
            },
            arch: `<form>
                <field name="name"/>
                <field name="${lineField}">
                    <list editable="bottom">
                        <field name="product_id"/>
                        <field name="display_type" column_invisible="1"/>
                        <field name="sc_adjustment_kind" column_invisible="1"/>
                        <field name="sc_price_history" widget="sc_price_history" readonly="1"/>
                    </list>
                </field>
            </form>`,
        });
        await contains('.o_field_widget[name="name"] input').edit("Still unsaved", { confirm: false });
        await contains('.o_field_widget[name="sc_price_history"] button').click();
        await animationFrame();
        expect('.o_field_widget[name="name"] input').toHaveValue("Still unsaved");
        expect.verifySteps(["read history", "open popup"]);
    });
}
