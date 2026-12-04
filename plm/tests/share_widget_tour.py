"""Browser check of the widget PlmShareProductImage on the lines of an order,
used by the modules that put it on their order lines (sale, purchase)."""


def share_widget_check_code(cell, expect_3d):
    """The JavaScript that checks the product cell of the order lines: the
    image of the first product, the folder of the second (no image), the PDF
    button, the 3D button only with plm_web_3d, and that a click on the image
    opens nothing and does not put the line in edition."""
    return """
      (async () => {
        const waitFor = async (selector) => {
            for (let i = 0; i < 100; i++) {
                const node = document.querySelector(selector);
                if (node) {
                    return node;
                }
                await new Promise((resolve) => setTimeout(resolve, 100));
            }
            throw new Error("not found: " + selector);
        };
        const cell = "%(cell)s .plm_m2o_avatar";
        const image = await waitFor(cell + " img");
        await waitFor(cell + " .fa-folder-open");
        await waitFor(cell + " .fa-file-pdf-o");
        await new Promise((resolve) => setTimeout(resolve, 300));
        const has3d = Boolean(document.querySelector(cell + " .fa-cube"));
        if (has3d !== %(expect_3d)s) {
            throw new Error("3D button shown: " + has3d);
        }
        image.click();
        await new Promise((resolve) => setTimeout(resolve, 300));
        if (document.querySelector(".modal")) {
            throw new Error("a dialog opened");
        }
        if (document.querySelector(".o_selected_row")) {
            throw new Error("the click put the line in edition");
        }
        console.log("test successful");
      })().catch((error) => console.error(error.message));
    """ % {"cell": cell, "expect_3d": "true" if expect_3d else "false"}
