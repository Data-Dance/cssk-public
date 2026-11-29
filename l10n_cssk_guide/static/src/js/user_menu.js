/** @odoo-module **/
// Copyright 2026 Data Dance s.r.o.
// License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import { _t } from "@web/core/l10n/translation";
import { browser } from "@web/core/browser/browser";
import { registry } from "@web/core/registry";

const GUIDE_URL = "/cssk/guide";

// In the user menu, before Odoo's own Help: the guide is for everyone on the
// server, not only for whoever can open Accounting's configuration.
function guideItem() {
    return {
        type: "item",
        id: "cssk_guide",
        description: _t("Guides"),
        href: GUIDE_URL,
        callback: () => {
            browser.open(GUIDE_URL, "_blank");
        },
        sequence: 15,
    };
}

registry.category("user_menuitems").add("cssk_guide", guideItem);
