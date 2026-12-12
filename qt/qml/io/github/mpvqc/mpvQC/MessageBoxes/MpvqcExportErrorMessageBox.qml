// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

import io.github.mpvqc.mpvQC.Components

MpvqcMessageBox {
    objectName: "exportErrorMessageBox"

    required property string reason

    title: qsTranslate("MessageBoxes", "Export Error")
    //: Shown when writing an exported QC document fails (permission denied, disk full, target directory missing, internal error). The reason follows in a second paragraph (probably in English).
    text: qsTranslate("MessageBoxes", "The document could not be exported.") + "\n\n" + reason
}
