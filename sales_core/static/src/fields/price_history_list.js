/** @odoo-module **/

import { registry } from "@web/core/registry";
import { ListController } from "@web/views/list/list_controller";
import { listView } from "@web/views/list/list_view";

export class SalesCorePriceHistoryListController extends ListController {
    async openRecord() {
        // History is a read-only reference popup. Keep the parent invoice open.
    }
}

registry.category("views").add("sc_price_history_list", {
    ...listView,
    Controller: SalesCorePriceHistoryListController,
});
