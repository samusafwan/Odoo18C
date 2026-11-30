/** @odoo-module **/

import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { user } from "@web/core/user";

function printInvoice(env, action) {
    const { path, report_context: reportContext } = action.params;
    const query = new URLSearchParams({
        context: JSON.stringify({ ...user.context, ...reportContext }),
    });
    const frame = document.createElement("iframe");
    frame.title = _t("Invoice PDF");
    frame.setAttribute("aria-hidden", "true");
    frame.tabIndex = -1;
    frame.style.cssText = "position: fixed; left: -1200px; top: 0; width: 1000px; height: 1000px; border: 0;";

    function cleanup() {
        clearTimeout(loadTimeout);
        frame.remove();
    }

    function showPrintError() {
        env.services.notification.add(_t("The browser could not open the invoice print dialog."), {
            type: "warning",
        });
        cleanup();
    }

    const loadTimeout = setTimeout(showPrintError, 120000);
    frame.addEventListener("error", showPrintError, { once: true });
    frame.addEventListener("load", () => {
        clearTimeout(loadTimeout);
        setTimeout(() => {
            try {
                const pdfWindow = frame.contentWindow;
                pdfWindow.addEventListener("afterprint", cleanup, { once: true });
                pdfWindow.focus();
                pdfWindow.print();
                // Some PDF viewers do not emit afterprint on the frame.
                setTimeout(cleanup, 600000);
            } catch {
                showPrintError();
            }
        }, 500);
    }, { once: true });
    frame.src = `${path}?${query}`;
    document.body.append(frame);
}

registry.category("actions").add("ss_invoice_direct_print.print", printInvoice);
