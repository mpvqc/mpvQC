// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

import io.github.mpvqc.mpvQC.Components

MpvqcMessageBox {
    objectName: "saveErrorMessageBox"

    required property string reason

    title: qsTranslate("MessageBoxes", "Save Error")
    //: Shown when saving the QC document fails (permission denied, disk full, target directory missing, internal error). The reason follows in a second paragraph (probably in English).
    text: qsTranslate("MessageBoxes", "The document could not be saved.") + "\n\n" + reason
}
