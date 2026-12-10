/** @odoo-module **/
import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { Dialog } from "@web/core/dialog/dialog";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

export class PriceHistoryDialog extends Component {
    static template = "ss_sales_core.PriceHistoryDialog";
    static components = { Dialog };
    static props = { close: Function, productId: Number, companyId: Number, productName: String };

    setup() {
        this.orm = useService("orm");
        this.title = _t("Price History — %s", this.props.productName);
        this.state = useState({ rows: [], customer: "", dateFrom: "", dateTo: "", offset: 0, hasMore: false, loading: false, error: "" });
        this.requestId = 0;
        onWillStart(() => this.load());
    }

    async load(offset = 0) {
        const requestId = ++this.requestId;
        this.state.loading = true;
        this.state.error = "";
        try {
            const result = await this.orm.call("ss.sales.price.history", "get_history", [], {
                product_id: this.props.productId, company_id: this.props.companyId,
                customer: this.state.customer, date_from: this.state.dateFrom || false,
                date_to: this.state.dateTo || false, offset,
            });
            if (requestId === this.requestId) {
                Object.assign(this.state, { rows: result.rows, hasMore: result.has_more, offset });
            }
        } catch (error) {
            if (requestId === this.requestId) {
                this.state.rows = [];
                this.state.error = error.data?.message || _t("History could not be loaded. Check your invoice access permissions.");
            }
        } finally {
            if (requestId === this.requestId) {
                this.state.loading = false;
            }
        }
    }
}

export class PriceHistoryField extends Component {
    static template = "ss_sales_core.PriceHistoryField";
    static props = { ...standardFieldProps };

    setup() {
        this.dialog = useService("dialog");
        this.notification = useService("notification");
    }

    openHistory() {
        const line = this.props.record.data;
        const document = this.props.record.model.root.data;
        const company = line.company_id || document.company_id;
        if (!line.product_id?.[0] || !company?.[0]) {
            this.notification.add(_t("Select a product and company first."), { type: "warning" });
            return;
        }
        // A field component deliberately bypasses action buttons/FormController.
        // It never calls save, update, doAction or create on either record.
        this.dialog.add(PriceHistoryDialog, {
            productId: line.product_id[0], companyId: company[0], productName: line.product_id[1],
        });
    }
}

registry.category("fields").add("ss_price_history", {
    component: PriceHistoryField, supportedTypes: ["boolean"], isEmpty: () => false,
});
