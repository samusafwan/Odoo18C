/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

export class SalesCorePriceHistory extends Component {
    static template = "sales_core.PriceHistory";
    static props = { ...standardFieldProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({ loading: false });
    }

    get productId() {
        const id = this.props.record.data.product_id?.[0];
        return Number.isInteger(id) && id > 0 ? id : false;
    }

    get visible() {
        const data = this.props.record.data;
        return Boolean(
            this.productId && !data.sc_adjustment_kind &&
            (!data.display_type || data.display_type === "product")
        );
    }

    async openHistory() {
        if (!this.visible || this.state.loading) {
            return;
        }
        this.state.loading = true;
        try {
            const action = await this.orm.call(
                "account.move.line", "sc_get_price_history_action", [this.productId]
            );
            // Keep the dirty document open even if another addon changes the action defaults.
            await this.action.doAction({ ...action, target: "new" });
        } finally {
            this.state.loading = false;
        }
    }
}

registry.category("fields").add("sc_price_history", {
    component: SalesCorePriceHistory,
    supportedTypes: ["boolean"],
    isEmpty: () => false,
});
