import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { PlmProductImage } from "@plm/js/product_image/product_image";
import { Many2OnePlmField, many2OnePlmField } from "@plm/js/many2one_widget/many2one_widget";

/**
 * PlmProductImage for the users outside engineering (sales, purchases): the
 * image (zoom on hover) and one button per kind of shared document, shown
 * when the product has it. No linked documents, so the native CAD files are
 * never shown nor opened; the server chooses the file each button opens.
 * Here the PDF of a drawing; a module adds its kind by patching buttons()
 * (plm_web_3d adds the 3D web model) and the server side
 * (product.product._plm_share_kinds and the methods that follow it).
 * A widget uses it in place of PlmProductImage through its components:
 * { PlmProductImage: PlmShareProductImage }.
 */
export class PlmShareProductImage extends PlmProductImage {
    static template = "plm.PlmShareProductImage";
    static infoKind = "share";
    // the server methods that list and open the shared documents; a widget
    // that applies its own rule on the server names its own
    static listMethod = "get_plm_share_documents";
    static openMethod = "action_plm_share_open";

    async fetchInfo(props) {
        return this.orm.call(props.resModel, this.constructor.listMethod, [[props.resId]]);
    }

    buttons() {
        const buttons = [];
        if (this.state.info.pdf) {
            buttons.push({
                kind: "pdf",
                label: _t("PDF"),
                title: _t("Show the PDF of the drawing"),
                icon: "picture_as_pdf",
            });
        }
        return buttons;
    }

    onClick(ev) {
        // the image shows its zoom only
        ev.preventDefault();
        ev.stopPropagation();
    }

    async open(kind) {
        const action = await this.orm.call(this.props.resModel, this.constructor.openMethod, [
            [this.props.resId],
            kind,
        ]);
        return this.action.doAction(action);
    }
}

/**
 * plm_many2one_image for the users outside engineering: any product field,
 * with the buttons of the shared documents in place of the linked documents.
 */
export class PlmShareMany2oneField extends Many2OnePlmField {
    static components = {
        ...Many2OnePlmField.components,
        PlmProductImage: PlmShareProductImage,
    };
}

registry.category("fields").add("plm_share_many2one_image", {
    ...many2OnePlmField,
    component: PlmShareMany2oneField,
});
