import { PosOrder } from "@point_of_sale/app/models/pos_order";
import { patch } from "@web/core/utils/patch";

patch(PosOrder.prototype, {
    waitForPushOrder() {
        // Core calls `OrderPaymentValidation.beforePostPushOrderResolve` (where
        // the message is sent and the POK fetched) only for orders that ask to
        // wait for the push, and core answers false.
        return this.config?.l10n_cz_eet2_enabled ? true : super.waitForPushOrder(...arguments);
    },
});
