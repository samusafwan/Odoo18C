/** @odoo-module **/

import { Component, onWillUnmount, useRef, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { user } from "@web/core/user";

class InvoicePrintPreview extends Component {
    static template = "odoo18_invoice_direct_print.InvoicePrintPreview";
    static props = ["*"];

    setup() {
        this.frame = useRef("pdfFrame");
        this.state = useState({ ready: false });
        const { path, report_context: reportContext } = this.props.action.params;
        const query = new URLSearchParams({
            context: JSON.stringify({ ...user.context, ...reportContext }),
        });
        this.pdfUrl = `${path}?${query}`;
        onWillUnmount(() => clearTimeout(this.printTimer));
    }

    onPdfLoad() {
        if (this.state.ready) {
            return;
        }
        this.state.ready = true;
        this.printTimer = setTimeout(() => this.printPdf(), 500);
    }

    printPdf() {
        const pdfWindow = this.frame.el?.contentWindow;
        if (!pdfWindow) {
            return;
        }
        try {
            pdfWindow.focus();
            pdfWindow.print();
        } catch {
            // The PDF viewer toolbar and new-tab link remain available.
        }
    }
}

registry.category("actions").add("odoo18_invoice_direct_print.preview", InvoicePrintPreview);
