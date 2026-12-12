// SPDX-FileCopyrightText: mpvQC developers
//
// SPDX-License-Identifier: GPL-3.0-or-later

import io.github.mpvqc.mpvQC.Components

MpvqcMessageBox {
    objectName: "backupErrorMessageBox"

    required property string reason

    title: qsTranslate("MessageBoxes", "Backup Error")
    //: Shown when a periodic backup of the QC document fails (permission denied, disk full, internal error). The reason follows in a second paragraph (probably in English).
    text: qsTranslate("MessageBoxes", "The backup could not be written.") + "\n\n" + reason
}
