// =============================================================================
// HYDRA-UMC SUITE - Qt Quick command deck shell
// Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
// GPL-3.0 - see LICENSE
//
// The one interface of HYDRA-UMC SUITE: a navigation sidebar and a single
// content area, bridged to Python by qt_suite.py. Same dark navy/cyan
// "command deck" look as HYDRA-UMC-OS-REBUILDER, HYDRA-UMC-UPDATER,
// URTC-TESTER and URTC-FLASHER, for ecosystem-wide visual consistency.
// =============================================================================
import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import QtQuick.VectorImage

ApplicationWindow {
    // The eye of a password field: it sits inside the field, shows what was typed on a press and hides it again on the next; its label says what the next press does.
    component EyeButton: ToolButton {
        property bool revealed: false
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        text: revealed ? "\uD83D\uDE48" : "\uD83D\uDC41"
        flat: true
        focusPolicy: Qt.TabFocus
        Accessible.name: suiteBackend.uiText(revealed ? "PASSWORD_EYE_HIDE" : "PASSWORD_EYE_SHOW")
        ToolTip.visible: hovered
        ToolTip.text: Accessible.name
        onClicked: revealed = !revealed
    }
    id: window
    width: 1920
    height: 1080
    minimumWidth: 1280
    minimumHeight: 800
    visible: true
    title: "HYDRA-UMC SUITE"
    color: "#07111e"

    Component.onCompleted: showMaximized()

    // The scale of the interface chosen in the Preferences: every text size goes through here. Reading the scale as a property of the window means a text
    // is only worked out again when the scale itself changes, not on every update of the program.
    readonly property real uiScale: suiteBackend.uiScaleFactor
    function fs(pixels) { return Math.max(1, Math.round(pixels * uiScale)) }

    // Closing the window first sends the writes that are waiting and closes the connections, then quits.
    onClosing: function(close) {
        if (!suiteBackend.shutdownDone) {
            close.accepted = false
            suiteBackend.shutdownAndQuit()
        }
    }

    // Documented single shortcut of the global STOP (Help/README): a bare
    // function key, application-wide, so it works on every panel; it does not
    // press a focused button (unlike Space) and closes nothing (unlike Esc).
    Shortcut {
        sequence: "F12"
        context: Qt.ApplicationShortcut
        autoRepeat: false
        onActivated: suiteBackend.stopAll()
    }

    // F11 toggles real full screen (the window starts maximized, with its native title bar).
    Shortcut {
        sequence: "F11"
        context: Qt.ApplicationShortcut
        autoRepeat: false
        onActivated: window.visibility = (window.visibility === Window.FullScreen ? Window.Maximized : Window.FullScreen)
    }

    property color panel: "#101d30"
    property color panelAlt: "#14253b"
    property color panelBorder: "#294965"
    property color textPrimary: "#edf7ff"
    property color muted: "#91a8bd"
    property color cyan: "#38d4e6"
    property color amber: "#f7b955"
    property color green: "#43db9b"
    // "root" | "industrial" | "urtc" | "hydraumc" - mirrors
    // NavSidebar's own QStackedWidget page index, named instead of
    // numbered since QML has no equivalent implicit page-order concept
    // worth relying on here.
    property string navPage: "root"
    // Which server row's credentials the shared dialog below is
    // currently editing - "" when none.
    property string credentialsConnId: ""

    // Generic destructive-action confirm, shared by any panel that
    // needs one (Admin Server's own restart today) - same real shape
    // as URTC-FLASHER's own requestConfigWrite/configConfirm.
    property string pendingConfirmTitle: ""
    property string pendingConfirmBody: ""
    property var pendingConfirmAction: null
    property string pendingConfirmLabel: ""

    // label is optional: the button says "Save" unless the caller names what it confirms.
    function requestConfirm(title, body, action, label) {
        pendingConfirmTitle = title
        pendingConfirmBody = body
        pendingConfirmAction = action
        pendingConfirmLabel = label ? label : ""
        confirmDialog.open()
    }

    function openCredentials(connId) {
        var creds = suiteBackend.serverCredentials(connId)
        window.credentialsConnId = connId
        credentialsUsernameField.text = creds.username
        credentialsPasswordField.text = creds.password
        credentialsRememberBox.checked = creds.remember
        credentialsCodeField.text = ""
        credentialsDialog.open()
    }

    component Card: Rectangle {
        color: window.panel
        radius: 16
        border.width: 1
        border.color: window.panelBorder
    }

    component SectionLabel: Text {
        color: window.muted
        font.family: "Bahnschrift"
        font.bold: true
        font.pixelSize: window.fs(10)
        Layout.topMargin: 10
        Layout.leftMargin: 10
    }

    // One nav leaf (a panel to show) or category (drills into a submenu).
    // Lays over an area that is pressed with the mouse so the Tab key reaches it and Enter or Space does the same
    component KeyTarget: Rectangle {
        id: keyTarget
        property string name: ""
        signal activated()
        anchors.fill: parent
        color: "transparent"
        radius: 4
        border.width: keyTarget.activeFocus ? 2 : 0
        border.color: window.cyan
        activeFocusOnTab: true
        Accessible.role: Accessible.Button
        Accessible.name: keyTarget.name
        Accessible.onPressAction: keyTarget.activated()
        Keys.onReturnPressed: keyTarget.activated()
        Keys.onEnterPressed: keyTarget.activated()
        Keys.onSpacePressed: keyTarget.activated()
    }

    component NavButton: Rectangle {
        id: navBtn
        property string label: ""
        property bool active: false
        property bool isCategory: false
        // what the end of a category shows: an arrow for a submenu, a chevron that says folded or open for a group of the grouped menu
        property string marker: "›"
        signal activated()
        Layout.fillWidth: true
        Layout.preferredHeight: 32
        radius: 8
        color: navBtn.active ? "#1a4967" : (area.containsMouse ? window.panelAlt : "transparent")
        border.width: navBtn.activeFocus ? 2 : (navBtn.active ? 1 : 0)
        border.color: navBtn.activeFocus ? window.cyan : window.green
        activeFocusOnTab: true
        Accessible.role: Accessible.Button
        Accessible.name: navBtn.label
        Accessible.onPressAction: navBtn.activated()
        Keys.onReturnPressed: navBtn.activated()
        Keys.onEnterPressed: navBtn.activated()
        Keys.onSpacePressed: navBtn.activated()
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 12
            anchors.rightMargin: 10
            spacing: 6
            Text {
                text: navBtn.label
                color: navBtn.isCategory ? window.cyan : window.textPrimary
                font.family: "Bahnschrift"
                font.bold: navBtn.isCategory
                font.pixelSize: window.fs(12)
                Layout.fillWidth: true
                elide: Text.ElideRight
            }
            Text {
                visible: navBtn.isCategory
                text: navBtn.marker
                color: window.muted
                font.pixelSize: window.fs(14)
            }
        }
        MouseArea { ToolTip.visible: containsMouse; ToolTip.delay: 600; ToolTip.text: suiteBackend.uiText("TIP_UI_NAVBTN");
            id: area
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: navBtn.activated()
        }
    }

    // The global STOP: one click, on every panel (F12 too) and over every window. A modal Dialog takes the presses outside itself, so a button
    // of the header could not be pressed while one is open: it is drawn in a popup above all the others, on the place the header keeps for it
    // (inside the window if the header does not fit).
    Popup {
        id: stopGuard
        objectName: "stopGuard"
        parent: Overlay.overlay
        z: 1000000
        modal: false
        focus: false
        closePolicy: Popup.NoAutoClose
        padding: 0
        background: null
        width: 120
        height: 52
        x: placed(window.width, stopSlot.x, stopSlot.parent.width, true)
        y: placed(window.height, stopSlot.y, stopSlot.parent.height, false)
        Component.onCompleted: open()
        // the first arguments only make the binding follow the layout
        function placed(size, offset, rowSize, across) {
            var at = stopSlot.mapToItem(null, 0, 0)
            return across ? Math.max(0, Math.min(size - width, at.x)) : Math.max(0, Math.min(size - height, at.y))
        }
        contentItem: Button {
            id: stopAllButton
            objectName: "stopAllButton"
            focusPolicy: Qt.NoFocus
            onClicked: suiteBackend.stopAll()
            Accessible.name: suiteBackend.uiText("STOP_ALL_TOOLTIP")
            ToolTip.visible: hovered
            ToolTip.text: suiteBackend.uiText("STOP_ALL_TOOLTIP")
            background: Rectangle {
                radius: 10
                color: stopAllButton.down ? "#8f0012" : (stopAllButton.hovered ? "#e0001d" : "#c40018")
                border.width: 2
                border.color: "#ff5d6f"
            }
            contentItem: Column {
                spacing: 0
                Text { width: stopAllButton.width; horizontalAlignment: Text.AlignHCenter; text: suiteBackend.uiText("STOP_ALL_LABEL"); color: "#ffffff"; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(20) }
                Text { width: stopAllButton.width; horizontalAlignment: Text.AlignHCenter; text: suiteBackend.uiText("STOP_ALL_CAPTION"); color: "#ffffff"; font.family: "Bahnschrift"; font.pixelSize: window.fs(10) }
            }
        }
    }

    // The assistant ("Hydri"), the port of STUDIO's: a small mascot over the work area with a bubble. It only explains, answers and opens screens:
    // nothing in it moves or changes a machine, and it lives below the header, the dialogs and the global STOP.
    Item {
        id: hydri
        objectName: "assistant"
        anchors.fill: parent
        z: 500
        property var view: suiteBackend.assistantView
        visible: view.visible === true
        readonly property real unit: view.scale || 1
        readonly property real mascotWidth: Math.round(56 * unit)
        readonly property real mascotHeight: Math.round(63 * unit)
        readonly property real maxLeft: Math.max(0, width - mascotWidth)
        readonly property real maxTop: Math.max(0, height - mascotHeight)
        property var dragged: null
        readonly property real restLeft: view.placed ? Math.max(0, Math.min(maxLeft, view.x * width)) : Math.max(0, width - 18 - mascotWidth)
        readonly property real restTop: view.placed ? Math.max(0, Math.min(maxTop, view.y * height)) : Math.max(0, height - 12 - mascotHeight)
        function moveTo(left, top) {
            if (width > 0 && height > 0)
                suiteBackend.assistantMove(Math.max(0, Math.min(maxLeft, left)) / width, Math.max(0, Math.min(maxTop, top)) / height)
        }

        Item {
            id: hydriMascot
            objectName: "assistantMascot"
            x: hydri.dragged ? hydri.dragged.x : hydri.restLeft
            y: hydri.dragged ? hydri.dragged.y : hydri.restTop
            width: hydri.mascotWidth
            height: hydri.mascotHeight
            opacity: hydri.view.away ? 0.55 : 1
            activeFocusOnTab: true
            Accessible.role: Accessible.Button
            Accessible.name: hydri.view.name + ". " + hydri.view.tip
            Accessible.onPressAction: suiteBackend.assistantAct("toggle")
            Keys.onReturnPressed: suiteBackend.assistantAct("toggle")
            Keys.onSpacePressed: suiteBackend.assistantAct("toggle")
            Keys.onLeftPressed: if (!hydri.view.pinned) hydri.moveTo(x - 24, y)
            Keys.onRightPressed: if (!hydri.view.pinned) hydri.moveTo(x + 24, y)
            Keys.onUpPressed: if (!hydri.view.pinned) hydri.moveTo(x, y - 24)
            Keys.onDownPressed: if (!hydri.view.pinned) hydri.moveTo(x, y + 24)

            // drawn on the 64 x 72 grid of STUDIO's mascot
            Item {
                id: hydriFigure
                width: 64
                height: 72
                anchors.centerIn: parent
                scale: hydri.mascotWidth / 64
                property real bob: 0
                transform: Translate { y: hydriFigure.bob }
                SequentialAnimation on bob {
                    running: hydri.visible && hydri.view.motion === true && !hydri.view.away && !hydri.dragged
                    loops: Animation.Infinite
                    alwaysRunToEnd: true
                    NumberAnimation { to: -3; duration: 1600; easing.type: Easing.InOutSine }
                    NumberAnimation { to: 0; duration: 1600; easing.type: Easing.InOutSine }
                }
                Rectangle { x: 31; y: 6; width: 2; height: 9; color: "#38bdf8" }
                Rectangle { x: 19; y: 5; width: 2; height: 13; rotation: -45; color: "#38bdf8" }
                Rectangle { x: 43; y: 5; width: 2; height: 13; rotation: 45; color: "#38bdf8" }
                Rectangle { x: 29; y: 1; width: 6; height: 6; radius: 3; color: "#38bdf8" }
                Rectangle { x: 12; y: 3; width: 6; height: 6; radius: 3; color: "#34d399" }
                Rectangle { x: 46; y: 3; width: 6; height: 6; radius: 3; color: "#fb7185" }
                Rectangle { x: 10; y: 14; width: 44; height: 34; radius: 12; color: "#0f2a3a"; border.width: 2; border.color: hydriMascot.activeFocus ? "#ffffff" : "#38bdf8" }
                Rectangle { x: 16; y: 22; width: 32; height: 16; radius: 8; color: "#020617"; border.width: 1; border.color: "#155e75" }
                Rectangle { x: 22; y: 27; width: 6; height: 6; radius: 3; color: "#67e8f9" }
                Rectangle { x: 36; y: 27; width: 6; height: 6; radius: 3; color: "#67e8f9" }
                Rectangle {
                    id: hydriMouth
                    x: 27; y: 42; width: 10; height: 2; radius: 2; color: "#67e8f9"
                    property bool talking: suiteBackend.assistantSpeaking
                    SequentialAnimation on height {
                        running: hydri.visible && hydri.view.motion === true && hydriMouth.talking
                        loops: Animation.Infinite
                        alwaysRunToEnd: true
                        NumberAnimation { to: 6; duration: 140 }
                        NumberAnimation { to: 2; duration: 140 }
                    }
                }
                Rectangle { x: 18; y: 50; width: 28; height: 16; radius: 7; color: "#0b2433"; border.width: 2; border.color: "#38bdf8" }
                Rectangle { x: 29; y: 55; width: 6; height: 6; radius: 3; color: "#34d399" }
            }
            MouseArea {
                objectName: "assistantMouse"
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: hydri.view.pinned ? Qt.PointingHandCursor : Qt.OpenHandCursor
                ToolTip.visible: containsMouse && !pressed
                ToolTip.delay: 600
                ToolTip.text: hydri.view.tip || ""
                property point from
                property bool moved: false
                onPressed: (mouse) => { from = mapToItem(hydri, mouse.x, mouse.y); moved = false }
                onPositionChanged: (mouse) => {
                    if (!pressed || hydri.view.pinned) return
                    var at = mapToItem(hydri, mouse.x, mouse.y)
                    var dx = at.x - from.x, dy = at.y - from.y
                    if (!moved && Math.abs(dx) + Math.abs(dy) < 4) return
                    moved = true
                    hydri.dragged = Qt.point(Math.max(0, Math.min(hydri.maxLeft, hydri.restLeft + dx)), Math.max(0, Math.min(hydri.maxTop, hydri.restTop + dy)))
                }
                // the release that ends a drag is not a press on the mascot
                onReleased: {
                    if (moved && hydri.dragged) {
                        var at = hydri.dragged
                        hydri.moveTo(at.x, at.y)
                        hydri.dragged = null
                    } else {
                        suiteBackend.assistantAct("toggle")
                    }
                }
                onCanceled: hydri.dragged = null
            }
        }

        Rectangle {
            id: hydriBubble
            objectName: "assistantBubble"
            visible: hydri.view.open === true
            width: Math.min(360, hydri.width - 16)
            height: Math.min(hydriColumn.implicitHeight + 24, hydri.height - 16)
            radius: 14
            color: window.panel
            border.width: 1
            border.color: window.cyan
            readonly property var spot: suiteBackend.assistantPlace(hydriMascot.x, hydriMascot.y, hydriMascot.width, hydriMascot.height, width, height, hydri.width, hydri.height)
            x: spot.x
            y: spot.y
            // a press on the bubble does not reach what is under it
            MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; ToolTip.visible: false; onWheel: (wheel) => wheel.accepted = true }
            Flickable {
                anchors.fill: parent
                anchors.margins: 12
                clip: true
                contentWidth: width
                contentHeight: hydriColumn.implicitHeight
                boundsBehavior: Flickable.StopAtBounds
                ColumnLayout {
                    id: hydriColumn
                    width: parent.width
                    spacing: 8
                    Text { objectName: "assistantMeta"; visible: text !== ""; text: hydri.view.meta || ""; textFormat: Text.PlainText; color: window.muted; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Text { objectName: "assistantTitle"; visible: text !== ""; text: hydri.view.title || ""; textFormat: Text.PlainText; color: window.cyan; font.bold: true; font.pixelSize: window.fs(12); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Text { objectName: "assistantBody"; text: hydri.view.body || ""; textFormat: Text.PlainText; color: window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.Wrap; Layout.fillWidth: true }
                    Flow {
                        Layout.fillWidth: true
                        spacing: 6
                        Repeater {
                            model: hydri.view.actions
                            delegate: Button {
                                required property var modelData
                                objectName: "assistantAction_" + modelData.id
                                text: modelData.label
                                enabled: modelData.enabled
                                highlighted: modelData.primary
                                ToolTip.visible: hovered
                                ToolTip.text: modelData.tip
                                onClicked: suiteBackend.assistantAct(modelData.id)
                            }
                        }
                    }
                    Text { visible: text !== ""; text: hydri.view.chipsTitle || ""; color: window.muted; font.pixelSize: window.fs(9); Layout.fillWidth: true }
                    Repeater {
                        model: hydri.view.chips
                        delegate: Button {
                            id: hydriChip
                            required property var modelData
                            flat: true
                            Layout.fillWidth: true
                            Accessible.name: modelData.label
                            ToolTip.visible: hovered
                            ToolTip.text: modelData.tip
                            onClicked: suiteBackend.assistantAct(modelData.id)
                            contentItem: Text { text: hydriChip.modelData.label; textFormat: Text.PlainText; color: window.cyan; font.pixelSize: window.fs(10); wrapMode: Text.Wrap }
                        }
                    }
                    Row {
                        spacing: 4
                        Repeater {
                            model: hydri.view.corner
                            delegate: Button {
                                required property var modelData
                                objectName: "assistantCorner_" + modelData.id
                                text: modelData.label
                                implicitWidth: 40
                                highlighted: modelData.on
                                Accessible.name: modelData.tip
                                ToolTip.visible: hovered
                                ToolTip.text: modelData.tip
                                // the pin keeps the place where the mascot is now
                                onClicked: {
                                    if (modelData.id === "pin") suiteBackend.assistantPin(hydriMascot.x / Math.max(1, hydri.width), hydriMascot.y / Math.max(1, hydri.height))
                                    else suiteBackend.assistantAct(modelData.id)
                                }
                            }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6
                        TextField {
                            id: hydriInput
                            objectName: "assistantInput"
                            Layout.fillWidth: true
                            maximumLength: 200
                            placeholderText: hydri.view.placeholder || ""
                            color: window.textPrimary
                            background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                            ToolTip.visible: hovered
                            ToolTip.text: hydri.view.inputTip || ""
                            function send() { var asked = text; text = ""; suiteBackend.assistantAsk(asked) }
                            onAccepted: send()
                        }
                        Button {
                            objectName: "assistantSend"
                            text: hydri.view.send || ""
                            enabled: hydriInput.text.trim() !== ""
                            ToolTip.visible: hovered
                            ToolTip.text: hydri.view.sendTip || ""
                            onClicked: hydriInput.send()
                        }
                    }
                }
            }
        }
    }

    // A newer SUITE exists: it only says so and links to the releases page. Switch: Updates.
    footer: Rectangle {
        id: suiteNoticeBar
        objectName: "suiteUpdateNotice"
        property var notice: suiteBackend.extras.updateNotice
        visible: (notice.text || "") !== ""
        implicitHeight: visible ? suiteNoticeRow.implicitHeight + 12 : 0
        color: "#0e3045"
        border.width: 1
        border.color: "#2d7695"
        RowLayout {
            id: suiteNoticeRow
            anchors.fill: parent
            anchors.margins: 6
            spacing: 10
            Text { objectName: "suiteUpdateNoticeText"; text: suiteNoticeBar.notice.text || ""; color: window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_UN_DOWNLOAD"); objectName: "suiteUpdateNoticeOpen"; visible: (suiteNoticeBar.notice.url || "") !== ""; text: suiteBackend.uiText("UPD_NOTICE_DOWNLOAD"); onClicked: Qt.openUrlExternally(suiteNoticeBar.notice.url) }
            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_HIDE_NOTICE"); objectName: "suiteUpdateNoticeHide"; text: suiteBackend.uiText("UPD_NOTICE_HIDE"); onClicked: suiteBackend.extras.dismissUpdateNotice() }
        }
    }

    header: ToolBar {
        // Explicit, not left implicit like the sibling apps' own header
        // ToolBars - a real on-screen check here showed those relying on
        // Basic style's own implicit sizing collapsing to 0 height for
        // THIS window (branding/status text all overlapping at the top-
        // left corner instead of laid out in a row). Sized to comfortably
        // fit the 50px icon box plus this Card's own 7px and this
        // RowLayout's own 10px margins top and bottom (50 + 2*7 + 2*10).
        height: 84
        background: Rectangle { color: "#07111e" }
        Card {
            anchors.fill: parent
            anchors.margins: 7
            RowLayout {
                anchors.fill: parent
                anchors.margins: 10
                spacing: 10
                Rectangle {
                    Layout.preferredWidth: 50
                    Layout.preferredHeight: 50
                    radius: 12
                    color: "#0e3045"
                    border.width: 1
                    border.color: "#2d7695"
                    VectorImage { anchors.fill: parent; anchors.margins: 7; source: suiteBackend.iconSource; visible: suiteBackend.iconSource !== "" }
                }
                ColumnLayout {
                    Layout.preferredWidth: 320
                    spacing: 0
                    Text { text: "HYDRA-UMC"; color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(10) }
                    Text { text: "SUITE"; color: window.textPrimary; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(19) }
                    Text { text: suiteBackend.uiText("QT_SUITE_TAGLINE"); color: window.muted; font.family: "Bahnschrift"; font.pixelSize: window.fs(8) }
                }
                Item { Layout.fillWidth: true }
                // Global STOP status: a clean result hides itself, anything else stays red.
                Rectangle {
                    visible: suiteBackend.stopAllText !== ""
                    Layout.maximumWidth: 460
                    Layout.preferredHeight: 40
                    Layout.preferredWidth: stopAllLabel.implicitWidth + 20
                    radius: 8
                    color: suiteBackend.stopAllSeverity === "error" ? "#c40018" : "transparent"
                    Text {
                        id: stopAllLabel
                        anchors.fill: parent
                        anchors.margins: 10
                        verticalAlignment: Text.AlignVCenter
                        elide: Text.ElideRight
                        text: suiteBackend.stopAllText
                        color: suiteBackend.stopAllSeverity === "ok" ? window.green : (suiteBackend.stopAllSeverity === "busy" ? window.amber : "#ffffff")
                        font.family: "Bahnschrift"
                        font.bold: true
                        font.pixelSize: window.fs(11)
                    }
                    ToolTip.visible: stopAllHover.hovered && suiteBackend.stopAllDetail !== ""
                    ToolTip.text: suiteBackend.stopAllDetail
                    HoverHandler { id: stopAllHover }
                }
                Button {
                    objectName: "stopReleaseButton"
                    visible: suiteBackend.canReleaseStop
                    text: suiteBackend.uiText("BTN_STOP_RELEASE")
                    ToolTip.visible: hovered
                    ToolTip.text: suiteBackend.uiText("TIP_UI_STOP_RELEASE")
                    onClicked: window.requestConfirm(suiteBackend.uiText("TITLE_STOP_RELEASE"), suiteBackend.uiText("MSG_STOP_RELEASE_CONFIRM"), function() { suiteBackend.releaseStop() }, suiteBackend.uiText("BTN_STOP_RELEASE"))
                }
                // The one stop state (the physical emergency stop together with the global stop): nothing is drawn until a server has said something.
                Rectangle {
                    objectName: "stopStateBadge"
                    visible: suiteBackend.stopStateText !== ""
                    Layout.preferredHeight: 32
                    Layout.preferredWidth: stopStateLabel.implicitWidth + 24
                    radius: 16
                    color: suiteBackend.stopStateSeverity === "error" ? "#7a0010" : "transparent"
                    border.width: 1
                    border.color: suiteBackend.stopStateSeverity === "error" ? "#ff5a6e" : (suiteBackend.stopStateSeverity === "ok" ? window.green : window.muted)
                    Text {
                        id: stopStateLabel
                        anchors.centerIn: parent
                        text: suiteBackend.stopStateText
                        color: suiteBackend.stopStateSeverity === "error" ? "#ffd5da" : (suiteBackend.stopStateSeverity === "ok" ? window.green : window.muted)
                        font.family: "Bahnschrift"
                        font.bold: true
                        font.pixelSize: window.fs(10)
                    }
                    ToolTip.visible: stopStateHover.hovered && suiteBackend.stopStateDetail !== ""
                    ToolTip.text: suiteBackend.stopStateDetail
                    HoverHandler { id: stopStateHover }
                }
                // A server that came back stopped after a restart: an administrator has to release it.
                Rectangle {
                    objectName: "stopStateNotice"
                    visible: suiteBackend.stopStateNotice !== ""
                    Layout.preferredHeight: 32
                    Layout.preferredWidth: stopStateNoticeLabel.implicitWidth + 24
                    radius: 16
                    color: "transparent"
                    border.width: 1
                    border.color: window.amber
                    Text {
                        id: stopStateNoticeLabel
                        anchors.centerIn: parent
                        text: suiteBackend.stopStateNotice
                        color: window.amber
                        font.family: "Bahnschrift"
                        font.bold: true
                        font.pixelSize: window.fs(10)
                    }
                }
                // Where the global STOP is drawn (stopGuard, below, holds the button).
                Item { id: stopSlot; objectName: "stopSlot"; Layout.preferredWidth: 120; Layout.preferredHeight: 52 }
                Text {
                    text: suiteBackend.connectionStatus === "connected" ? "● " + suiteBackend.uiText("STATUS_CONNECTED") : (suiteBackend.connectionStatus === "connecting" ? "▲ " + suiteBackend.uiText("STATUS_CONNECTING") : "○ " + suiteBackend.uiText("STATUS_DISCONNECTED"))
                    color: suiteBackend.connectionStatus === "connected" ? window.green : (suiteBackend.connectionStatus === "connecting" ? window.amber : window.muted)
                    font.family: "Bahnschrift"
                    font.bold: true
                    font.pixelSize: window.fs(11)
                }
                Text {
                    objectName: "linkAgeNotice"
                    visible: suiteBackend.linkAgeText !== ""
                    text: "! " + suiteBackend.linkAgeText
                    color: window.amber
                    font.bold: true
                    font.pixelSize: window.fs(11)
                }
                Text { text: "v" + suiteBackend.version; color: window.muted; font.family: "Bahnschrift"; font.pixelSize: window.fs(10) }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_APPMENU");
                    id: appMenuButton
                    objectName: "appMenuButton"
                    text: "\u2261"
                    font.pixelSize: window.fs(18)
                    implicitWidth: 40
                    implicitHeight: 40
                    Accessible.name: suiteBackend.uiText("MENU_FILE").replace("&", "")
                    onClicked: appMenu.popup()
                    Menu {
                        id: appMenu
                        Menu {
                            title: suiteBackend.uiText("MENU_LANGUAGE").replace("&", "")
                            Repeater {
                                model: suiteBackend.languageOptions
                                delegate: MenuItem { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_LANG");
                                    required property var modelData
                                    text: modelData.label
                                    checkable: true
                                    checked: modelData.current
                                    onTriggered: suiteBackend.setLanguage(modelData.code)
                                }
                            }
                        }
                        MenuItem { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_HM_TOUR"); objectName: "menuGuidedTour"; visible: suiteBackend.toursEnabled; height: visible ? implicitHeight : 0; text: suiteBackend.welcomeTourLabel; onTriggered: suiteBackend.startTour("welcome") }
                        MenuItem { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_HELPSCREEN"); objectName: "menuHelpScreen"; text: suiteBackend.uiText("MENU_HELP_SCREEN"); onTriggered: suiteBackend.openHelp() }
                        MenuItem { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_DIAG"); text: suiteBackend.uiText("BTN_EXPORT_DIAGNOSTICS"); onTriggered: diagnosticsDialog.open() }
                        MenuItem { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_EXPORT_SETTINGS"); objectName: "menuExportSettings"; text: suiteBackend.uiText("BTN_EXPORT_SETTINGS"); onTriggered: settingsExportDialog.open() }
                        MenuItem { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_IMPORT_SETTINGS"); objectName: "menuImportSettings"; text: suiteBackend.uiText("BTN_IMPORT_SETTINGS"); onTriggered: settingsImportDialog.open() }
                        MenuItem { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SHORTCUTS"); text: suiteBackend.uiText("MENU_SHORTCUTS").replace("&", ""); onTriggered: shortcutsDialog.open() }
                        MenuItem { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SH_ABOUT"); text: suiteBackend.uiText("MENU_ABOUT"); onTriggered: aboutDialog.open() }
                        MenuSeparator {}
                        MenuItem { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_QUIT"); text: suiteBackend.uiText("MENU_QUIT"); onTriggered: window.close() }
                    }
                }
            }
        }
    }

    // Real, shared credentials editor - ported from server_browser.py's
    // own CredentialsDialog (a small modal QDialog there). Opened via
    // window.openCredentials(connId), which pre-fills both fields from
    // the real, currently-stored values.
    Dialog {
        id: credentialsDialog
        anchors.centerIn: parent
        modal: true
        width: 360
        title: suiteBackend.uiText("TITLE_EDIT_CREDENTIALS")
        standardButtons: Dialog.Ok | Dialog.Cancel
        background: Rectangle { color: window.panel; radius: 16; border.width: 1; border.color: window.panelBorder }
        contentItem: ColumnLayout {
            spacing: 10
            RowLayout {
                Text { text: suiteBackend.uiText("LBL_USERNAME"); color: window.muted; Layout.preferredWidth: 90 }
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_AG_USER");
                    id: credentialsUsernameField
                    Layout.fillWidth: true
                    color: window.textPrimary
                    background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                }
            }
            RowLayout {
                Text { text: suiteBackend.uiText("COMMON_PASSWORD"); color: window.muted; Layout.preferredWidth: 90 }
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PASS");
                    id: credentialsPasswordField
                    Layout.fillWidth: true
                    echoMode: pwEye1.revealed ? TextInput.Normal : TextInput.Password
                    rightPadding: 44
                    EyeButton { id: pwEye1 }
                    color: window.textPrimary
                    background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                }
            }
            RowLayout {
                Text { text: suiteBackend.uiText("LBL_LOGIN_CODE"); color: window.muted; Layout.preferredWidth: 90; wrapMode: Text.WordWrap }
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TP_CODE_OR_REC");
                    id: credentialsCodeField
                    objectName: "credentialsCodeField"
                    Layout.fillWidth: true
                    color: window.textPrimary
                    background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                }
            }
            CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_REMEMBER");
                id: credentialsRememberBox
                objectName: "credentialsRememberBox"
                text: suiteBackend.uiText("LBL_REMEMBER_SERVER")
                palette.windowText: window.textPrimary
            }
            Text {
                text: suiteBackend.secureStoreAvailable ? suiteBackend.uiText("HINT_REMEMBER_SECURE") : suiteBackend.uiText("HINT_REMEMBER_NO_STORE")
                color: suiteBackend.secureStoreAvailable ? window.muted : window.amber
                font.pixelSize: window.fs(10)
                wrapMode: Text.WordWrap
                Layout.preferredWidth: 330
            }
        }
        onAccepted: suiteBackend.saveServerCredentials(window.credentialsConnId, credentialsUsernameField.text, credentialsPasswordField.text, credentialsRememberBox.checked, credentialsCodeField.text)
    }

    FileDialog {
        options: FileDialog.DontUseNativeDialog
        popupType: Popup.Item
        id: diagnosticsDialog
        title: suiteBackend.uiText("TITLE_EXPORT_DIAGNOSTICS")
        fileMode: FileDialog.SaveFile
        nameFilters: ["Zip (*.zip)"]
        onAccepted: suiteBackend.exportDiagnostics(selectedFile.toString())
    }

    FileDialog {
        options: FileDialog.DontUseNativeDialog
        popupType: Popup.Item
        id: settingsExportDialog
        title: suiteBackend.uiText("BTN_EXPORT_SETTINGS")
        fileMode: FileDialog.SaveFile
        nameFilters: ["JSON (*.json)"]
        onAccepted: suiteBackend.exportSettings(selectedFile.toString())
    }

    FileDialog {
        options: FileDialog.DontUseNativeDialog
        popupType: Popup.Item
        id: settingsImportDialog
        title: suiteBackend.uiText("BTN_IMPORT_SETTINGS")
        fileMode: FileDialog.OpenFile
        nameFilters: ["JSON (*.json)"]
        onAccepted: suiteBackend.importSettings(selectedFile.toString())
    }

    Dialog {
        id: tourDialog
        objectName: "tourDialog"
        anchors.centerIn: parent
        modal: false
        width: 440
        closePolicy: Popup.CloseOnEscape
        onClosed: suiteBackend.tourClose()
        Connections {
            target: suiteBackend
            function onTourChanged() {
                if (suiteBackend.tourView.title !== undefined) tourDialog.open()
                else tourDialog.close()
            }
        }
        background: Rectangle { color: window.panel; radius: 16; border.width: 1; border.color: window.cyan }
        contentItem: ColumnLayout {
            spacing: 8
            focus: true
            Keys.onRightPressed: suiteBackend.tourNext()
            Keys.onLeftPressed: suiteBackend.tourBack()
            Text { objectName: "tourStep"; text: suiteBackend.tourView.step || ""; color: "#556070"; font.pixelSize: window.fs(9) }
            Text { objectName: "tourTitle"; text: suiteBackend.tourView.title || ""; color: window.cyan; font.bold: true; font.pixelSize: window.fs(14); wrapMode: Text.WordWrap; Layout.fillWidth: true }
            Text { objectName: "tourBody"; text: suiteBackend.tourView.body || ""; color: window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
            Text { text: suiteBackend.tourView.keys || ""; color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TR_NEVER"); objectName: "tourNever"; flat: true; text: suiteBackend.tourView.neverLabel || ""; onClicked: suiteBackend.tourNever() }
                Item { Layout.fillWidth: true }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TR_BACK"); objectName: "tourBack"; text: suiteBackend.tourView.backLabel || ""; enabled: suiteBackend.tourView.canBack === true; onClicked: suiteBackend.tourBack() }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TR_NEXT"); objectName: "tourNext"; text: suiteBackend.tourView.nextLabel || ""; onClicked: suiteBackend.tourNext() }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TR_SKIP"); objectName: "tourClose"; text: suiteBackend.tourView.closeLabel || ""; onClicked: suiteBackend.tourClose() }
            }
        }
    }

    Dialog {
        id: shortcutsDialog
        anchors.centerIn: parent
        modal: true
        width: 420
        title: suiteBackend.uiText("TITLE_SHORTCUTS")
        standardButtons: Dialog.Close
        background: Rectangle { color: window.panel; radius: 16; border.width: 1; border.color: window.panelBorder }
        contentItem: Text { text: suiteBackend.uiText("MSG_SHORTCUTS"); color: window.textPrimary; wrapMode: Text.WordWrap }
    }

    Dialog {
        id: aboutDialog
        objectName: "aboutDialog"
        anchors.centerIn: parent
        modal: true
        width: 440
        title: suiteBackend.uiText("TITLE_ABOUT")
        standardButtons: Dialog.Close
        background: Rectangle { color: window.panel; radius: 16; border.width: 1; border.color: window.panelBorder }
        contentItem: ColumnLayout {
            spacing: 8
            VectorImage { Layout.alignment: Qt.AlignHCenter; Layout.preferredWidth: 88; Layout.preferredHeight: 88; source: suiteBackend.iconSource; visible: suiteBackend.iconSource !== "" }
            Text {
                Layout.alignment: Qt.AlignHCenter
                textFormat: Text.RichText
                text: "HYDRA<span style=\"color:#43db9b\">-UM</span><span style=\"color:#ee6b80\">C</span> <span style=\"color:#38d4e6\">SUITE</span>"
                color: window.textPrimary
                font.family: "Bahnschrift"
                font.bold: true
                font.pixelSize: window.fs(22)
            }
            Text { text: suiteBackend.uiText("ABOUT_TAGLINE"); color: window.cyan; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter; Layout.fillWidth: true; font.pixelSize: window.fs(11) }
            Text { text: suiteBackend.uiText("ABOUT_DESCRIPTION"); color: window.muted; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter; Layout.fillWidth: true; font.pixelSize: window.fs(11) }
            GridLayout {
                columns: 2
                columnSpacing: 12
                Layout.alignment: Qt.AlignHCenter
                Text { text: suiteBackend.uiText("ABOUT_VERSION_SUITE"); color: window.muted; font.pixelSize: window.fs(11) }
                Text { text: suiteBackend.aboutInfo.version; color: window.textPrimary; font.pixelSize: window.fs(11) }
                Text { text: suiteBackend.uiText("ABOUT_VERSION_SERVER"); color: window.muted; font.pixelSize: window.fs(11) }
                Text { text: suiteBackend.aboutInfo.serverVersion; color: window.textPrimary; font.pixelSize: window.fs(11) }
                Text { text: suiteBackend.uiText("ABOUT_AUTHOR"); color: window.muted; font.pixelSize: window.fs(11) }
                Text { text: suiteBackend.aboutInfo.author; color: window.textPrimary; font.pixelSize: window.fs(11) }
                Text { text: suiteBackend.uiText("ABOUT_EMAIL"); color: window.muted; font.pixelSize: window.fs(11) }
                Text { text: suiteBackend.aboutInfo.email; color: window.textPrimary; font.pixelSize: window.fs(11) }
                Text { text: suiteBackend.uiText("ABOUT_LICENSE"); color: window.muted; font.pixelSize: window.fs(11) }
                Text { text: suiteBackend.aboutInfo.license; color: window.textPrimary; font.pixelSize: window.fs(11) }
            }
        }
    }

    FileDialog {
        options: FileDialog.DontUseNativeDialog
        popupType: Popup.Item
        id: xyTableSaveDialog
        title: suiteBackend.uiText("BTN_SAVE_CONFIG")
        fileMode: FileDialog.SaveFile
        nameFilters: ["JSON (*.json)"]
        onAccepted: suiteBackend.saveXyTableConfig(selectedFile.toString())
    }

    FileDialog {
        options: FileDialog.DontUseNativeDialog
        popupType: Popup.Item
        id: auditExportDialog
        title: suiteBackend.uiText("AUDIT_EXPORT")
        fileMode: FileDialog.SaveFile
        nameFilters: ["JSON Lines (*.jsonl)"]
        onAccepted: suiteBackend.exportAudit(selectedFile.toString())
    }

    Dialog {
        id: confirmDialog
        anchors.centerIn: parent
        modal: true
        width: 420
        title: window.pendingConfirmTitle
        standardButtons: Dialog.Cancel
        background: Rectangle { color: window.panel; radius: 16; border.width: 1; border.color: window.panelBorder }
        contentItem: ColumnLayout {
            spacing: 14
            Text { text: window.pendingConfirmBody; color: window.textPrimary; wrapMode: Text.WordWrap; Layout.preferredWidth: 380 }
            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CD_OK");
                text: window.pendingConfirmLabel !== "" ? window.pendingConfirmLabel : suiteBackend.uiText("COMMON_SAVE")
                Layout.fillWidth: true
                onClicked: { confirmDialog.close(); if (window.pendingConfirmAction) window.pendingConfirmAction() }
            }
        }
    }

    // The erase of the F-RAM asks for the word typed; the server and the bridge ask for it again.
    Dialog {
        id: framEraseDialog
        objectName: "framEraseDialog"
        anchors.centerIn: parent
        modal: true
        width: 420
        title: suiteBackend.uiText("TITLE_FRAMOP_ERASE")
        standardButtons: Dialog.Cancel
        background: Rectangle { color: window.panel; radius: 16; border.width: 1; border.color: window.panelBorder }
        contentItem: ColumnLayout {
            spacing: 12
            Text { text: suiteBackend.uiText("MSG_FRAMOP_ERASE_BODY").replace("{word}", suiteBackend.framEraseWord); color: window.textPrimary; wrapMode: Text.WordWrap; Layout.preferredWidth: 380 }
            TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_FR_WORD");
                id: framEraseWordField
                objectName: "framEraseWordField"
                Layout.fillWidth: true
                placeholderText: suiteBackend.uiText("LBL_FRAMOP_ERASE_PLACEHOLDER").replace("{word}", suiteBackend.framEraseWord)
            }
            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_FR_ERASE_OK");
                objectName: "framEraseConfirm"
                text: suiteBackend.uiText("BTN_FRAMOP_ERASE_CONFIRM")
                Layout.fillWidth: true
                enabled: suiteBackend.framWordMatches(framEraseWordField.text)
                onClicked: { var word = framEraseWordField.text; framEraseDialog.close(); suiteBackend.flasherFramErase(word) }
            }
        }
    }

    // A Work with points out of reach that could be loaded scaled about the base of the robot asks first.
    Connections {
        target: suiteBackend
        function onWorkScaleOffered(title, body, label) {
            window.requestConfirm(title, body, function() { suiteBackend.applyWorkScale() }, label)
        }
        function onQuitConfirmRequested(title, body, label) {
            window.requestConfirm(title, body, function() { suiteBackend.confirmQuit() }, label)
        }
        function onCombinedConfirmRequested(title, body, label) {
            window.requestConfirm(title, body, function() { suiteBackend.confirmCombined() }, label)
        }
    }

    // What a server reported back (a refusal, a limit, a lowered target) stays here until dismissed.
    Rectangle {
        id: noticeBar
        objectName: "noticeBar"
        visible: suiteBackend.noticeText !== ""
        z: 100
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 18
        width: Math.min(parent.width - 60, 900)
        height: noticeLabel.implicitHeight + 24
        radius: 10
        color: suiteBackend.noticeSeverity === "info" ? "#0e2f3d" : "#3a2c0a"
        border.width: 1
        border.color: suiteBackend.noticeSeverity === "info" ? window.cyan : window.amber
        RowLayout {
            anchors.fill: parent
            anchors.margins: 12
            spacing: 10
            Text {
                id: noticeLabel
                objectName: "noticeText"
                text: suiteBackend.noticeText
                color: suiteBackend.noticeSeverity === "info" ? "#d8f6ff" : "#ffe9b8"
                font.bold: true
                font.pixelSize: window.fs(12)
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
            }
            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CLOSE_NOTICE");
                objectName: "noticeDismiss"
                text: "×"
                implicitWidth: 30
                implicitHeight: 30
                Accessible.name: suiteBackend.uiText("COMMON_CLOSE")
                onClicked: suiteBackend.dismissNotice()
            }
        }
    }

    RowLayout {
        anchors.fill: parent
        anchors.margins: 16
        spacing: 14

        // -- Nav sidebar - real taxonomy from qt_suite.py's own
        // rootItems/industrialItems/urtcItems/hydraumcItems/
        // hydraumcEcosystemItems, transcribed from nav_items.py's
        // ROOT_ITEMS/etc. (see that module's own comment). --
        Card {
            Layout.preferredWidth: 260
            Layout.fillHeight: true
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 10
                spacing: 3

                // The grouped menu: every screen in one list, in groups that fold (nothing is entered and left). The earlier menu below is kept as the
                // "classic menu" of the Preferences.
                Flickable {
                    id: groupedMenu
                    objectName: "groupedMenu"
                    visible: !suiteBackend.classicMenu
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    contentWidth: width
                    contentHeight: groupedColumn.implicitHeight
                    boundsBehavior: Flickable.StopAtBounds
                    ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
                    Component.onCompleted: Qt.callLater(function() { suiteBackend.navFitHeight(window.height) })
                    ColumnLayout {
                        id: groupedColumn
                        width: groupedMenu.width
                        spacing: 3
                        Repeater {
                            model: suiteBackend.navGroups
                            delegate: ColumnLayout {
                                id: groupBox
                                required property var modelData
                                Layout.fillWidth: true
                                spacing: 3
                                NavButton {
                                    objectName: "navGroup_" + groupBox.modelData.id
                                    label: groupBox.modelData.label
                                    isCategory: true
                                    marker: groupBox.modelData.open ? "▾" : "▸"
                                    onActivated: suiteBackend.toggleNavGroup(groupBox.modelData.id)
                                }
                                Repeater {
                                    model: groupBox.modelData.open ? groupBox.modelData.entries : []
                                    delegate: NavButton {
                                        required property var modelData
                                        objectName: "navEntry_" + modelData.id
                                        label: modelData.label
                                        active: modelData.active
                                        onActivated: suiteBackend.navigatePanel(modelData.key)
                                    }
                                }
                            }
                        }
                    }
                }

                // Root page
                ColumnLayout {
                    visible: suiteBackend.classicMenu && window.navPage === "root"
                    Layout.fillWidth: true
                    spacing: 3
                    Repeater {
                        model: suiteBackend.rootItems
                        delegate: NavButton {
                            required property var modelData
                            label: modelData.label
                            active: suiteBackend.activePanel === modelData.key
                            onActivated: suiteBackend.navigatePanel(modelData.key)
                        }
                    }
                    SectionLabel { text: suiteBackend.uiText("NAV_SECTION_RESOURCES") }
                    NavButton { label: suiteBackend.uiText("NAV_CATEGORY_INDUSTRIAL"); isCategory: true; onActivated: window.navPage = "industrial" }
                    NavButton { label: suiteBackend.uiText("NAV_CATEGORY_URTC"); isCategory: true; onActivated: window.navPage = "urtc" }
                    NavButton { label: suiteBackend.uiText("NAV_CATEGORY_HYDRA_UMC"); isCategory: true; onActivated: window.navPage = "hydraumc" }
                }

                // Industrial / URTC / HYDRA-UMC submenus - same real
                // back-to-root control nav_items.py's
                // _build_submenu_page gives each one.
                ColumnLayout {
                    visible: suiteBackend.classicMenu && window.navPage !== "root"
                    Layout.fillWidth: true
                    spacing: 3
                    NavButton { label: "‹ " + suiteBackend.uiText("NAV_BACK_TO_ROOT"); onActivated: window.navPage = "root" }
                    SectionLabel {
                        text: window.navPage === "industrial" ? suiteBackend.uiText("NAV_CATEGORY_INDUSTRIAL")
                            : window.navPage === "urtc" ? suiteBackend.uiText("NAV_CATEGORY_URTC")
                            : suiteBackend.uiText("NAV_CATEGORY_HYDRA_UMC")
                    }
                    Repeater {
                        model: window.navPage === "industrial" ? suiteBackend.industrialItems
                            : window.navPage === "urtc" ? suiteBackend.urtcItems
                            : suiteBackend.hydraumcItems
                        delegate: NavButton {
                            required property var modelData
                            label: modelData.label
                            active: suiteBackend.activePanel === modelData.key
                            onActivated: suiteBackend.navigatePanel(modelData.key)
                        }
                    }
                    SectionLabel {
                        visible: window.navPage === "hydraumc"
                        text: suiteBackend.uiText("NAV_SECTION_ECOSYSTEM")
                    }
                    Repeater {
                        model: window.navPage === "hydraumc" ? suiteBackend.hydraumcEcosystemItems : []
                        delegate: NavButton {
                            required property var modelData
                            label: modelData.label
                            active: suiteBackend.activePanel === modelData.key
                            onActivated: suiteBackend.navigatePanel(modelData.key)
                        }
                    }
                }
                Item { visible: suiteBackend.classicMenu; Layout.fillHeight: true }
            }
        }

        // -- Content area - one panel at a time, the same
        // sidebar-plus-single-content-pane shape as HYDRA-UMC-STUDIO. --
        Card {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Text {
                objectName: "settingsLockedNote"
                visible: suiteBackend.settingsLocked
                text: suiteBackend.uiText("LBL_SETTINGS_ADMIN_ONLY")
                color: "#fbbf24"
                font.bold: true
                font.pixelSize: window.fs(11)
                anchors.top: parent.top
                anchors.right: parent.right
                anchors.margins: 6
                z: 10
            }
            // "Group / Screen" and, on a tab of the configuration, the tabs in their four groups (the grouped menu only).
            Column {
                id: navHeader
                objectName: "navHeader"
                visible: !suiteBackend.classicMenu && suiteBackend.navTitle !== ""
                anchors.top: parent.top
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.topMargin: 10
                anchors.leftMargin: 16
                anchors.rightMargin: 16
                spacing: 6
                Text {
                    objectName: "navTitle"
                    text: suiteBackend.navTitle
                    color: window.muted
                    font.family: "Bahnschrift"
                    font.bold: true
                    font.pixelSize: window.fs(11)
                }
                Repeater {
                    model: suiteBackend.settingsTabs
                    delegate: Flow {
                        id: tabGroup
                        required property var modelData
                        width: navHeader.width
                        spacing: 6
                        Text {
                            text: tabGroup.modelData.label
                            color: window.cyan
                            font.bold: true
                            font.pixelSize: window.fs(10)
                            height: 30
                            verticalAlignment: Text.AlignVCenter
                            rightPadding: 4
                        }
                        Repeater {
                            model: tabGroup.modelData.tabs
                            delegate: Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_NV_OPEN");
                                required property var modelData
                                objectName: "settingsTab_" + modelData.key
                                text: modelData.label
                                highlighted: modelData.active
                                implicitHeight: 30
                                onClicked: suiteBackend.navigatePanel(modelData.key)
                            }
                        }
                    }
                }
            }
            Loader {
                id: contentLoader
                anchors.fill: parent
                anchors.margins: 16
                anchors.topMargin: navHeader.visible ? navHeader.y + navHeader.height + 8 : 16
                enabled: !suiteBackend.settingsLocked
                opacity: suiteBackend.settingsLocked ? 0.6 : 1.0
                sourceComponent: {
                    if (suiteBackend.activePanel === "logs") return logsComponent
                    if (suiteBackend.activePanel === "overview") return overviewComponent
                    if (suiteBackend.activePanel === "swarm") return swarmComponent
                    if (suiteBackend.activePanel === "updates") return updatesComponent
                    if (suiteBackend.activePanel === "servers") return serversComponent
                    if (suiteBackend.activePanel === "robot") return robotComponent
                    if (suiteBackend.activePanel === "trajectory") return trajectoryComponent
                    if (suiteBackend.activePanel === "ai_family") return aiFamilyComponent
                    if (suiteBackend.activePanel === "admin_clients") return adminClientsComponent
                    if (suiteBackend.activePanel === "admin_logs") return adminLogsComponent
                    if (suiteBackend.activePanel === "admin_server") return adminServerComponent
                    if (suiteBackend.activePanel === "ecosystem_services") return ecosystemServicesComponent
                    if (suiteBackend.activePanel === "ecosystem_telemetry") return ecosystemTelemetryComponent
                    if (suiteBackend.activePanel === "xy_table") return xyTableComponent
                    if (suiteBackend.activePanel === "rack") return rackComponent
                    if (suiteBackend.activePanel === "pick_and_place") return pickAndPlaceComponent
                    if (suiteBackend.activePanel === "kinematic_brain_stage") return kinematicBrainStageComponent
                    if (suiteBackend.activePanel === "cnc") return moduleConfigComponent
                    if (suiteBackend.activePanel === "laser") return moduleConfigComponent
                    if (suiteBackend.activePanel === "heated_bed") return moduleConfigComponent
                    if (suiteBackend.activePanel === "vacuum_table") return moduleConfigComponent
                    if (suiteBackend.activePanel === "atc") return atcComponent
                    if (suiteBackend.activePanel === "cameras") return camerasComponent
                    if (suiteBackend.activePanel === "camera_media") return cameraMediaComponent
                    if (suiteBackend.activePanel === "urtc_flasher") return flasherComponent
                    if (suiteBackend.activePanel === "hydra_flasher") return flasherComponent
                    if (suiteBackend.activePanel === "urtc_tester") return testerComponent
                    if (suiteBackend.activePanel === "hydra_tester") return testerComponent
                    if (suiteBackend.activePanel === "viewport") return viewportComponent
                    if (suiteBackend.activePanel === "robots_catalog") return robotsCatalogComponent
                    if (suiteBackend.activePanel === "safety_limits") return safetyLimitsComponent
                    if (suiteBackend.activePanel === "audit_record") return auditRecordComponent
                    if (suiteBackend.activePanel === "users") return usersComponent
                    if (suiteBackend.activePanel === "submitted_models") return submittedModelsComponent
                    if (suiteBackend.activePanel === "system_supervisor") return supervisorComponent
                    if (suiteBackend.activePanel === "ecosystem_health") return ecosystemHealthComponent
                    if (suiteBackend.activePanel === "ecosystem_map") return ecosystemMapComponent
                    if (suiteBackend.activePanel.indexOf("setup_") === 0) return setupComponent
                    if (suiteBackend.activePanel === "ecosystem_planning") return planningComponent
                    return null
                }
            }
        }
    }

    Component {
        id: serversComponent
        ColumnLayout {
            width: contentLoader.width
            height: contentLoader.height
            spacing: 10
            Text { text: suiteBackend.uiText("HEADING_SERVERS"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SCAN");
                    text: suiteBackend.serverScanning ? "..." : suiteBackend.uiText("BTN_SCAN_NETWORK")
                    enabled: !suiteBackend.serverScanning
                    onClicked: suiteBackend.scanServers()
                }
                Text { text: suiteBackend.serverScanStatus; color: window.muted; font.pixelSize: window.fs(10) }
            }
            Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: window.panelBorder }
            RowLayout {
                Layout.fillWidth: true
                spacing: 6
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_HOST");
                    id: hostField
                    placeholderText: suiteBackend.uiText("PLACEHOLDER_HOST")
                    color: window.textPrimary
                    Layout.fillWidth: true
                    background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                }
                SpinBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_INT_PORT");
                    id: portSpin
                    from: 1; to: 65535
                    value: suiteBackend.defaultServerPort
                    editable: true
                    Layout.preferredWidth: 140
                }
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_AG_USER");
                    id: userField
                    placeholderText: suiteBackend.uiText("LBL_USERNAME")
                    color: window.textPrimary
                    Layout.preferredWidth: 110
                    background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                }
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PASS");
                    id: passField
                    placeholderText: suiteBackend.uiText("COMMON_PASSWORD")
                    echoMode: pwEye2.revealed ? TextInput.Normal : TextInput.Password
                    rightPadding: 44
                    EyeButton { id: pwEye2 }
                    color: window.textPrimary
                    Layout.preferredWidth: 110
                    background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                }
                CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_REMEMBER");
                    id: rememberBox
                    objectName: "rememberBox"
                    checked: true
                    text: suiteBackend.uiText("LBL_REMEMBER_SERVER")
                    palette.windowText: window.textPrimary
                }
                CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_ADD_HTTPS");
                    id: httpsBox
                    objectName: "httpsBox"
                    text: "HTTPS"
                    palette.windowText: window.textPrimary
                }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_ADDSERVER");
                    text: suiteBackend.uiText("BTN_ADD")
                    onClicked: {
                        suiteBackend.addManualServer(hostField.text, portSpin.value, userField.text, passField.text, rememberBox.checked, httpsBox.checked)
                        hostField.text = ""
                    }
                }
            }
            Text {
                text: suiteBackend.secureStoreAvailable ? suiteBackend.uiText("HINT_REMEMBER_SECURE") : suiteBackend.uiText("HINT_REMEMBER_NO_STORE")
                color: suiteBackend.secureStoreAvailable ? "#556070" : window.amber
                font.pixelSize: window.fs(10)
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
            }
            Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: window.panelBorder }
            RowLayout {
                Layout.fillWidth: true
                Text { text: suiteBackend.uiText("COL_SERVER"); color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 200 }
                Text { text: suiteBackend.uiText("COL_HOST"); color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 180 }
                Text { text: suiteBackend.uiText("COMMON_ROBOTS"); color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 80 }
                Text { text: suiteBackend.uiText("COL_STATUS"); color: window.muted; font.pixelSize: window.fs(10); Layout.fillWidth: true }
            }
            ListView {
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                model: suiteBackend.serverRows
                spacing: 4
                delegate: Rectangle {
                    required property var modelData
                    width: ListView.view.width
                    height: 34
                    radius: 8
                    color: modelData.active ? "#1a4967" : window.panelAlt
                    border.width: modelData.active ? 1 : 0
                    border.color: window.green
                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 8
                        anchors.rightMargin: 8
                        Text { textFormat: Text.PlainText; text: modelData.name; color: window.textPrimary; font.bold: modelData.active; font.pixelSize: window.fs(11); Layout.preferredWidth: 192; elide: Text.ElideRight }
                        Text { text: modelData.hostPort; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); Layout.preferredWidth: 172 }
                        Text { text: modelData.robotCount; color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 72 }
                        Text {
                            text: (modelData.statusText === suiteBackend.uiText("STATUS_CONNECTED") ? "● " : (modelData.loginDetail !== "" ? "✕ " : "▲ ")) + modelData.statusText
                            color: modelData.statusText === suiteBackend.uiText("STATUS_CONNECTED") ? window.green
                                : (modelData.loginDetail !== "" ? "#ee6b80" : window.amber)
                            font.pixelSize: window.fs(10)
                            Layout.fillWidth: true
                            ToolTip.visible: modelData.loginDetail !== "" && statusHover.hovered
                            ToolTip.text: modelData.loginDetail
                            HoverHandler { id: statusHover }
                        }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_REMEMBER");
                            checked: modelData.remembered
                            text: suiteBackend.uiText("LBL_REMEMBERED")
                            palette.windowText: window.muted
                            font.pixelSize: window.fs(10)
                            onToggled: suiteBackend.setServerRemembered(modelData.connId, checked)
                        }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SETACTIVE"); text: suiteBackend.uiText("BTN_SET_ACTIVE"); implicitHeight: 26; onClicked: suiteBackend.setActiveServer(modelData.connId) }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_EDITCRED"); text: suiteBackend.uiText("BTN_EDIT_CREDENTIALS"); implicitHeight: 26; onClicked: window.openCredentials(modelData.connId) }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SIGNOUT"); objectName: "signOutButton"; text: suiteBackend.uiText("BTN_SIGN_OUT"); implicitHeight: 26; onClicked: { var connId = modelData.connId; window.requestConfirm(suiteBackend.uiText("BTN_SIGN_OUT"), suiteBackend.uiText("MSG_CONFIRM_SIGN_OUT"), function() { suiteBackend.signOutServer(connId) }, suiteBackend.uiText("BTN_SIGN_OUT")) } }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_REMOVESERVER"); text: suiteBackend.uiText("BTN_REMOVE_SELECTED"); implicitHeight: 26; onClicked: { var connId = modelData.connId; window.requestConfirm(suiteBackend.uiText("BTN_REMOVE_SELECTED"), suiteBackend.uiText("MSG_CONFIRM_REMOVE_SERVER"), function() { suiteBackend.removeServer(connId) }, suiteBackend.uiText("BTN_REMOVE_SELECTED")) } }
                    }
                }
            }
        }
    }

    Component {
        id: robotComponent
        // The panel scrolls: joints, combined mode, playback and accessories are taller than a 1080p window.
        Flickable {
            objectName: "robotScroll"
            width: contentLoader.width
            height: contentLoader.height
            contentWidth: width
            contentHeight: robotColumn.implicitHeight
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar {}
        ColumnLayout {
            id: robotColumn
            width: parent.width - 12
            spacing: 14
            Text { text: suiteBackend.uiText("HEADING_ROBOT_CONTROL"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
            ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_NV_PICKROBOT");
                id: robotCombo
                Layout.preferredWidth: 260
                model: suiteBackend.robotOptions
                textRole: "label"
                valueRole: "id"
                Component.onCompleted: currentIndex = indexOfValue(suiteBackend.selectedRobotId)
                Connections {
                    target: suiteBackend
                    function onChanged() {
                        var idx = robotCombo.indexOfValue(suiteBackend.selectedRobotId)
                        if (idx !== robotCombo.currentIndex) robotCombo.currentIndex = idx
                    }
                }
                onActivated: suiteBackend.selectRobot(currentValue)
            }
            Card {
                id: accessCard
                objectName: "accessCard"
                Layout.fillWidth: true
                Layout.preferredHeight: accessColumn.implicitHeight + 24
                property bool showList: false
                ColumnLayout {
                    id: accessColumn
                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: 8
                    Flow {
                        Layout.fillWidth: true
                        spacing: 8
                        Row {
                            spacing: 0
                            Button {
                                objectName: "modeLiveButton"
                                text: suiteBackend.uiText("ACCESS_MODE_LIVE")
                                checkable: true
                                checked: suiteBackend.selectedRobotMode === "live"
                                ToolTip.visible: hovered
                                ToolTip.text: suiteBackend.uiText("ACCESS_MODE_LIVE_HINT")
                                onClicked: suiteBackend.setSelectedRobotMode("live")
                            }
                            Button {
                                objectName: "modeSimButton"
                                text: suiteBackend.uiText("ACCESS_MODE_SIM")
                                checkable: true
                                checked: suiteBackend.selectedRobotMode === "sim"
                                ToolTip.visible: hovered
                                ToolTip.text: suiteBackend.uiText("ACCESS_MODE_SIM_HINT")
                                onClicked: suiteBackend.setSelectedRobotMode("sim")
                            }
                        }
                        Text {
                            visible: suiteBackend.selectedRobotMode === "sim"
                            text: suiteBackend.uiText("ACCESS_SIM_NOTICE")
                            color: window.amber
                            font.bold: true
                            font.pixelSize: window.fs(11)
                            height: 32
                            verticalAlignment: Text.AlignVCenter
                        }
                        Rectangle {
                            height: 32
                            width: badgeText.implicitWidth + 20
                            radius: 8
                            color: suiteBackend.selectedRobotAccess.standing === "mine" ? "#123a1c"
                                : (suiteBackend.selectedRobotAccess.standing === "free" ? window.panelAlt
                                : (suiteBackend.selectedRobotAccess.standing === "other-controller" ? "#3a2c0a" : "#3a1018"))
                            Text {
                                id: badgeText
                                objectName: "accessBadge"
                                anchors.centerIn: parent
                                text: suiteBackend.selectedRobotAccess.text
                                color: window.textPrimary
                                font.bold: true
                                font.pixelSize: window.fs(11)
                            }
                        }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RA_RESERVE");
                            objectName: "reserveButton"
                            visible: suiteBackend.selectedRobotAccess.canReserve
                            enabled: !suiteBackend.accessBusy
                            text: suiteBackend.uiText("ACCESS_RESERVE")
                            onClicked: suiteBackend.claimSelectedRobot()
                        }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RA_RELEASE");
                            objectName: "releaseButton"
                            visible: suiteBackend.selectedRobotAccess.canRelease
                            enabled: !suiteBackend.accessBusy
                            text: suiteBackend.uiText("ACCESS_RELEASE")
                            onClicked: suiteBackend.releaseSelectedRobot()
                        }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RA_TAKEOVER");
                            objectName: "takeOverButton"
                            visible: suiteBackend.selectedRobotAccess.canTakeOver
                            enabled: !suiteBackend.accessBusy
                            text: suiteBackend.uiText("ACCESS_TAKE_OVER")
                            onClicked: window.requestConfirm(
                                suiteBackend.uiText("ACCESS_TAKE_OVER"),
                                suiteBackend.uiText("ACCESS_CONFIRM_TAKE_OVER"),
                                function() { suiteBackend.takeOverSelectedRobot() },
                                suiteBackend.uiText("ACCESS_TAKE_OVER"))
                        }
                        Button {
                            objectName: "jogArmButton"
                            visible: suiteBackend.jogArmRequired
                            enabled: !suiteBackend.accessBusy && suiteBackend.selectedRobotArm.canToggle
                            text: suiteBackend.selectedRobotArm.armed
                                ? suiteBackend.uiText("ACCESS_DISARM") + " (" + suiteBackend.selectedRobotArm.seconds + " s)"
                                : suiteBackend.uiText("ACCESS_ARM")
                            ToolTip.visible: hovered
                            ToolTip.text: suiteBackend.uiText("ACCESS_ARM_HINT")
                            onClicked: suiteBackend.toggleJogArm()
                        }
                        Rectangle {
                            visible: suiteBackend.selectedRobotSafeMode.disabled === true
                            height: 32
                            width: safeModeText.implicitWidth + 20
                            radius: 8
                            color: "#3a1018"
                            Text {
                                id: safeModeText
                                objectName: "safeModeBadge"
                                anchors.centerIn: parent
                                text: suiteBackend.selectedRobotSafeMode.text
                                color: window.textPrimary
                                font.bold: true
                                font.pixelSize: window.fs(11)
                            }
                        }
                        Button {
                            objectName: "safeModeDisableButton"
                            visible: suiteBackend.selectedRobotSafeMode.canDisable === true
                            text: suiteBackend.uiText("COMMON_DISABLE")
                            ToolTip.visible: hovered
                            ToolTip.text: suiteBackend.uiText("ACCESS_DISABLE_HINT")
                            onClicked: suiteBackend.disableSelectedRobot()
                        }
                        Button {
                            objectName: "safeModeEnableButton"
                            visible: suiteBackend.selectedRobotSafeMode.canEnable === true
                            enabled: !suiteBackend.accessBusy
                            text: suiteBackend.uiText("COMMON_ENABLE")
                            ToolTip.visible: hovered
                            ToolTip.text: suiteBackend.uiText("ACCESS_ENABLE_HINT")
                            onClicked: window.requestConfirm(
                                suiteBackend.uiText("COMMON_ENABLE"),
                                suiteBackend.uiText("ACCESS_CONFIRM_ENABLE"),
                                function() { suiteBackend.enableSelectedRobot() },
                                suiteBackend.uiText("COMMON_ENABLE"))
                        }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RA_LIST");
                            objectName: "claimsListButton"
                            flat: true
                            text: suiteBackend.uiText("ACCESS_LIST_TOGGLE") + " (" + suiteBackend.claimsRows.length + ")"
                            onClicked: accessCard.showList = !accessCard.showList
                        }
                    }
                    ColumnLayout {
                        visible: accessCard.showList
                        Layout.fillWidth: true
                        spacing: 3
                        Text { visible: suiteBackend.claimsRows.length === 0; text: suiteBackend.uiText("ACCESS_LIST_EMPTY"); color: "#556070"; font.pixelSize: window.fs(11) }
                        Repeater {
                            model: suiteBackend.claimsRows
                            delegate: RowLayout {
                                required property var modelData
                                Layout.fillWidth: true
                                spacing: 10
                                Text { textFormat: Text.PlainText; text: modelData.robot; color: modelData.mine ? window.green : window.textPrimary; font.bold: true; font.pixelSize: window.fs(11); Layout.preferredWidth: 150 }
                                Text { text: modelData.owner; color: window.muted; font.pixelSize: window.fs(11); Layout.preferredWidth: 130 }
                                Text { textFormat: Text.PlainText; text: modelData.controller; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); Layout.fillWidth: true; elide: Text.ElideRight }
                                Text { text: modelData.left; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10) }
                            }
                        }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PF_LISTEN");
                            objectName: "listenOnlyCheck"
                            text: suiteBackend.uiText("ACCESS_LISTEN_ONLY")
                            checked: suiteBackend.listenOnly
                            palette.windowText: window.muted
                            onToggled: suiteBackend.setListenOnly(checked)
                        }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_LISTEN_SERVER");
                            objectName: "listenOnlyServerCheck"
                            text: suiteBackend.uiText("ACCESS_LISTEN_ONLY_SERVER")
                            checked: suiteBackend.listenOnlyServer
                            enabled: suiteBackend.canSetListenOnlyServer
                            palette.windowText: window.muted
                            onToggled: suiteBackend.setListenOnlyServer(checked)
                        }
                        Text {
                            visible: suiteBackend.listenOnly || suiteBackend.listenOnlyServer
                            text: suiteBackend.uiText("ACCESS_LISTEN_ONLY_NOTICE")
                            color: window.amber
                            font.bold: true
                            font.pixelSize: window.fs(11)
                        }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RA_SIM");
                            text: suiteBackend.uiText("ACCESS_DEFAULT_SIM")
                            checked: suiteBackend.defaultRobotModeSim
                            palette.windowText: window.muted
                            onToggled: suiteBackend.setDefaultRobotModeSim(checked)
                        }
                        RowLayout {
                            spacing: 8
                            Text { text: suiteBackend.uiText("ACCESS_CONDITIONAL_LABEL"); color: window.muted; font.pixelSize: window.fs(11) }
                            ComboBox {
                                id: conditionalCombo
                                objectName: "conditionalModeCombo"
                                Layout.preferredWidth: 340
                                model: suiteBackend.conditionalModeOptions
                                textRole: "label"
                                valueRole: "value"
                                Component.onCompleted: currentIndex = indexOfValue(suiteBackend.conditionalMode)
                                onActivated: suiteBackend.setConditionalMode(currentValue)
                                ToolTip.visible: hovered
                                ToolTip.text: suiteBackend.uiText("ACCESS_CONDITIONAL_HINT")
                            }
                        }
                    }
                }
            }
            Card {
                Layout.fillWidth: true
                Layout.preferredHeight: jointsColumn.implicitHeight + 28
                ColumnLayout {
                    id: jointsColumn
                    anchors.fill: parent
                    anchors.margins: 14
                    spacing: 8
                    Text { text: suiteBackend.uiText("GROUP_JOINTS"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                    Repeater {
                        // Six rows that stay: a list made anew on every change would destroy the slider being dragged.
                        model: 6
                        delegate: RowLayout {
                            id: jointRow
                            required property int index
                            property var modelData: suiteBackend.selectedRobotJoints[index]
                            Layout.fillWidth: true
                            spacing: 8
                            Text { text: modelData.name.toUpperCase(); color: window.muted; font.bold: true; Layout.preferredWidth: 30 }
                            Slider { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_JOINT");
                                id: jointSlider
                                Layout.fillWidth: true
                                objectName: "jointSlider_" + jointRow.index
                                from: jointRow.modelData.min; to: jointRow.modelData.max
                                Binding on value { when: !jointSlider.pressed; value: jointRow.modelData.value; restoreMode: Binding.RestoreNone }
                                enabled: suiteBackend.canJogRobot
                                onMoved: suiteBackend.setJoint(jointRow.modelData.name, value)
                            }
                            Text { text: modelData.known === false ? "?" : modelData.value.toFixed(1) + "°"; color: window.textPrimary; font.family: "Cascadia Mono"; Layout.preferredWidth: 55 }
                        }
                    }
                    Text { text: suiteBackend.uiText("GROUP_STEP_MOVES"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                    RowLayout {
                        spacing: 8
                        Text { text: suiteBackend.uiText("LBL_JOG_STEP"); color: window.muted }
                        ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_JOG_STEP");
                            objectName: "jogStepCombo"
                            enabled: suiteBackend.canControlRobot
                            model: suiteBackend.jogStepOptions
                            currentIndex: suiteBackend.jogStepOptions.indexOf(suiteBackend.selectedRobotJogStep)
                            onActivated: suiteBackend.setJogStep(suiteBackend.jogStepOptions[currentIndex])
                        }
                    }
                    Flow {
                        Layout.fillWidth: true
                        spacing: 6
                        Repeater {
                            model: ["x-", "x+", "y-", "y+", "z-", "z+"]
                            delegate: Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_JOG_XYZ");
                                required property string modelData
                                objectName: "jogButton_" + modelData
                                text: modelData.toUpperCase()
                                enabled: suiteBackend.canJogCartesian
                                onClicked: suiteBackend.jogCartesian(modelData[0], modelData[1] === "+" ? 1 : -1)
                            }
                        }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_JOG_J1"); objectName: "jogButton_j1-"; text: "J1-"; enabled: suiteBackend.canJogRobot; onClicked: suiteBackend.jogBase(-1) }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_JOG_J1"); objectName: "jogButton_j1+"; text: "J1+"; enabled: suiteBackend.canJogRobot; onClicked: suiteBackend.jogBase(1) }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_HOME_POSE"); objectName: "homePoseButton"; text: suiteBackend.uiText("BTN_HOME_POSE"); enabled: suiteBackend.canHomeRobot; onClicked: suiteBackend.requestHomePose(false) }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RESET_POSE"); objectName: "resetPoseButton"; text: suiteBackend.uiText("BTN_RESET_POSE"); enabled: suiteBackend.canHomeRobot; onClicked: suiteBackend.requestHomePose(true) }
                    }
                }
            }
            Card {
                Layout.fillWidth: true
                Layout.preferredHeight: combineBody.implicitHeight + 28
                ColumnLayout {
                    id: combineBody
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.margins: 14
                    spacing: 6
                    RowLayout {
                        Layout.fillWidth: true
                        Text { text: suiteBackend.uiText("GROUP_COMBINE"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                        Item { Layout.fillWidth: true }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_COMBINE");
                            objectName: "combinedModeSwitch"
                            text: suiteBackend.uiText("COMBINE_SWITCH")
                            palette.windowText: window.textPrimary
                            checked: suiteBackend.extras.combinedModeEnabled
                            onToggled: suiteBackend.extras.setCombinedModeEnabled(checked)
                        }
                    }
                    Text { objectName: "combinedStatus"; text: suiteBackend.extras.combinedStatus; color: window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Text { visible: !suiteBackend.extras.combinedModeEnabled; text: suiteBackend.uiText("COMBINE_SWITCH_HINT"); color: window.muted; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Flow {
                        visible: suiteBackend.extras.combinedModeEnabled
                        Layout.fillWidth: true
                        spacing: 12
                        Repeater {
                            model: suiteBackend.extras.combineOptions
                            delegate: CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RD_COMBINE");
                                required property var modelData
                                objectName: "combineOption_" + modelData.id
                                text: modelData.name
                                palette.windowText: window.textPrimary
                                enabled: suiteBackend.canControlRobot
                                checked: modelData.checked
                                onToggled: suiteBackend.extras.toggleCombine(modelData.id, checked)
                            }
                        }
                    }
                    Text { visible: suiteBackend.extras.combinedModeEnabled && suiteBackend.extras.combineOptions.length === 0; text: suiteBackend.uiText("COMBINE_NO_OTHERS"); color: window.muted; font.pixelSize: window.fs(10) }
                }
            }
            Card {
                Layout.fillWidth: true
                Layout.preferredHeight: playbackColumn.implicitHeight + 28
                ColumnLayout {
                    id: playbackColumn
                    anchors.fill: parent
                    anchors.margins: 14
                    spacing: 8
                    Text { text: suiteBackend.uiText("GROUP_PLAYBACK"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                    RowLayout {
                        spacing: 8
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PLAY"); objectName: "playButton"; text: suiteBackend.uiText("BTN_PLAYBACK_PLAY"); enabled: suiteBackend.selectedRobotTransport.canPlay; onClicked: suiteBackend.extras.requestPlay() }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PAUSE"); objectName: "pauseButton"; text: suiteBackend.selectedRobotTransport.paused ? suiteBackend.uiText("BTN_PLAYBACK_CONTINUE") : suiteBackend.uiText("COMMON_PAUSE"); enabled: suiteBackend.selectedRobotTransport.canPause; onClicked: suiteBackend.pauseSelectedRobot() }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_STOPPLAY"); objectName: "stopButton"; text: suiteBackend.uiText("BTN_PLAYBACK_STOP"); enabled: suiteBackend.selectedRobotTransport.canStop; onClicked: suiteBackend.stopSelectedRobot() }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        Text { text: suiteBackend.uiText("COMMON_SPEED"); color: window.muted; Layout.preferredWidth: 90 }
                        Slider { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SPEED"); Layout.fillWidth: true; from: 10; to: 500; value: suiteBackend.selectedRobotSpeed; enabled: suiteBackend.canControlRobot; onMoved: suiteBackend.setRobotSpeed(Math.round(value)) }
                        Text { text: suiteBackend.selectedRobotSpeed + "%"; color: window.textPrimary; Layout.preferredWidth: 45 }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        Text { text: suiteBackend.uiText("LBL_ACCELERATION"); color: window.muted; Layout.preferredWidth: 90 }
                        Slider { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_ACCEL"); Layout.fillWidth: true; from: 10; to: 500; value: suiteBackend.selectedRobotAcceleration; enabled: suiteBackend.canControlRobot; onMoved: suiteBackend.setRobotAcceleration(Math.round(value)) }
                        Text { text: suiteBackend.selectedRobotAcceleration + "%"; color: window.textPrimary; Layout.preferredWidth: 45 }
                    }
                }
            }
            Card {
                Layout.fillWidth: true
                Layout.preferredHeight: ioColumn.implicitHeight + 28
                ColumnLayout {
                    id: ioColumn
                    anchors.fill: parent
                    anchors.margins: 14
                    spacing: 8
                    Text { text: suiteBackend.uiText("GROUP_TOOL_ACCESSORIES"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                    RowLayout {
                        spacing: 8
                        Text { text: suiteBackend.uiText("LBL_URTC_TOOL"); color: window.muted; Layout.preferredWidth: 90 }
                        ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RD_TOOL");
                            id: toolCombo
                            objectName: "toolCombo"
                            Layout.preferredWidth: 320
                            enabled: suiteBackend.canControlRobot
                            model: suiteBackend.toolOptions
                            currentIndex: model.indexOf(suiteBackend.selectedRobotTool)
                            Connections {
                                target: suiteBackend
                                function onChanged() { toolCombo.currentIndex = toolCombo.model.indexOf(suiteBackend.selectedRobotTool) }
                            }
                            // The tool decides what the robot does with the following moves: it asks first, and
                            // declining puts the selector back on the tool the robot really has.
                            onActivated: {
                                var chosen = model[currentIndex]
                                currentIndex = model.indexOf(suiteBackend.selectedRobotTool)
                                if (chosen !== suiteBackend.selectedRobotTool) {
                                    window.requestConfirm(
                                        suiteBackend.uiText("TITLE_CONFIRM_TOOL"),
                                        suiteBackend.uiText("MSG_CONFIRM_TOOL").replace("{tool}", chosen),
                                        function() { suiteBackend.setSelectedRobotTool(chosen) },
                                        suiteBackend.uiText("TITLE_CONFIRM_TOOL"))
                                }
                            }
                        }
                    }
                    RowLayout {
                        spacing: 8
                        Repeater {
                            model: 2
                            delegate: Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_VALVE");
                                required property int index
                                text: suiteBackend.uiText(index === 0 ? "LBL_VALVE_1" : "LBL_VALVE_2")
                                checkable: true
                                checked: suiteBackend.selectedRobotValves[index] === true
                                enabled: suiteBackend.canControlRobot
                                onClicked: suiteBackend.setSelectedValve(index, checked)
                            }
                        }
                        Repeater {
                            model: 2
                            delegate: Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_KB_PUMP");
                                required property int index
                                text: suiteBackend.uiText(index === 0 ? "LBL_PUMP_1" : "LBL_PUMP_2")
                                checkable: true
                                checked: suiteBackend.selectedRobotPumps[index] === true
                                enabled: suiteBackend.canControlRobot
                                onClicked: suiteBackend.setSelectedPump(index, checked)
                            }
                        }
                    }
                }
            }
            Item { Layout.fillHeight: true }
        }
        }
    }

    Component {
        id: trajectoryComponent
        ColumnLayout {
            id: trajectoryRoot
            width: contentLoader.width
            height: contentLoader.height
            spacing: 10
            property int selectedRow: -1
            Text { text: suiteBackend.uiText("HEADING_TRAJECTORY"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
            Text { text: suiteBackend.selectedRobotLabel; color: window.muted; font.pixelSize: window.fs(11) }
            Text { objectName: "loadedWorkText"; textFormat: Text.PlainText; visible: text !== ""; text: suiteBackend.loadedWorkText; color: window.muted; font.pixelSize: window.fs(11) }
            RowLayout {
                Layout.fillWidth: true
                Text { text: suiteBackend.uiText("COL_TIME"); color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 100 }
                Text { text: suiteBackend.uiText("HEADING_ROBOT_CONTROL") + " (J1…J6)"; color: window.muted; font.pixelSize: window.fs(10); Layout.fillWidth: true }
            }
            ListView {
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                model: suiteBackend.trajectoryPoints
                spacing: 3
                delegate: Rectangle {
                    required property var modelData
                    required property int index
                    width: ListView.view.width
                    height: 28
                    radius: 6
                    color: trajectoryRoot.selectedRow === index ? "#1a4967" : (index % 2 === 0 ? "transparent" : window.panelAlt)
                    border.width: trajectoryRoot.selectedRow === index ? 1 : 0
                    border.color: window.green
                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 6
                        Text { textFormat: Text.PlainText; text: modelData.time; color: window.textPrimary; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); Layout.preferredWidth: 94 }
                        Text { text: modelData.joints; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); Layout.fillWidth: true }
                    }
                    MouseArea { hoverEnabled: true; ToolTip.visible: containsMouse; ToolTip.delay: 600; ToolTip.text: suiteBackend.uiText("TIP_UI_ROW"); anchors.fill: parent; onClicked: trajectoryRoot.selectedRow = index }
                    KeyTarget { objectName: "trajectoryRowKey"; name: modelData.time + " " + modelData.joints; onActivated: trajectoryRoot.selectedRow = index }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RECORD");
                    text: suiteBackend.uiText("BTN_RECORD_POSE")
                    enabled: suiteBackend.canControlRobot
                    onClicked: {
                        suiteBackend.recordTrajectoryPoint()
                        trajectoryRoot.selectedRow = suiteBackend.trajectoryPoints.length - 1
                    }
                }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_JOGTO");
                    text: suiteBackend.uiText("BTN_JOG_TO_POINT")
                    enabled: suiteBackend.canControlRobot && trajectoryRoot.selectedRow >= 0
                    onClicked: suiteBackend.applyTrajectoryPoint(trajectoryRoot.selectedRow)
                }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PT_DELETE");
                    text: suiteBackend.uiText("BTN_DELETE_POINT")
                    enabled: trajectoryRoot.selectedRow >= 0
                    onClicked: {
                        suiteBackend.deleteTrajectoryPoint(trajectoryRoot.selectedRow)
                        trajectoryRoot.selectedRow = -1
                    }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_EXPORT_WORK");
                    objectName: "exportWorkButton"
                    text: suiteBackend.uiText("BTN_EXPORT_WORK")
                    enabled: suiteBackend.trajectoryPoints.length > 0
                    onClicked: { workNameField.text = "trajectory_1"; exportWorkDialog.open() }
                }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_IMPORT_WORK");
                    objectName: "importWorkButton"
                    text: suiteBackend.uiText("BTN_IMPORT_WORK")
                    enabled: suiteBackend.canControlRobot
                    onClicked: { suiteBackend.refreshWorkFiles(); importWorkDialog.open() }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PT_UP");
                    objectName: "pointUpButton"
                    text: suiteBackend.uiText("TRJ_UP")
                    enabled: trajectoryRoot.selectedRow > 0
                    onClicked: { suiteBackend.extras.moveTrajectoryPoint(trajectoryRoot.selectedRow, -1); trajectoryRoot.selectedRow -= 1 }
                }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PT_DOWN");
                    objectName: "pointDownButton"
                    text: suiteBackend.uiText("TRJ_DOWN")
                    enabled: trajectoryRoot.selectedRow >= 0 && trajectoryRoot.selectedRow < suiteBackend.trajectoryPoints.length - 1
                    onClicked: { suiteBackend.extras.moveTrajectoryPoint(trajectoryRoot.selectedRow, 1); trajectoryRoot.selectedRow += 1 }
                }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_DUP");
                    objectName: "pointDuplicateButton"
                    text: suiteBackend.uiText("TRJ_DUPLICATE")
                    enabled: trajectoryRoot.selectedRow >= 0
                    onClicked: suiteBackend.extras.duplicateTrajectoryPoint(trajectoryRoot.selectedRow)
                }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SEND");
                    objectName: "sendTrajectoryButton"
                    text: suiteBackend.uiText("TRJ_SEND")
                    enabled: suiteBackend.canControlRobot && suiteBackend.trajectoryPoints.length > 0
                    onClicked: suiteBackend.extras.requestSend()
                }
                CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PREVIEW");
                    objectName: "previewSwitch"
                    text: suiteBackend.uiText("TRJ_PREVIEW_SWITCH")
                    palette.windowText: window.textPrimary
                    checked: suiteBackend.extras.previewEnabled
                    onToggled: suiteBackend.extras.setPreviewEnabled(checked)
                }
            }
            // Move the selected point to a typed position (millimetres): the joints are solved by the inverse kinematics of the model
            // and a position out of its reach is refused with the reason.
            RowLayout {
                id: pointPositionRow
                objectName: "pointPositionRow"
                Layout.fillWidth: true
                spacing: 6
                enabled: trajectoryRoot.selectedRow >= 0
                function refill() {
                    var position = trajectoryRoot.selectedRow >= 0 ? suiteBackend.extras.trajectoryPointPosition(trajectoryRoot.selectedRow) : ({})
                    pointXField.text = position.x !== undefined ? position.x : ""
                    pointYField.text = position.y !== undefined ? position.y : ""
                    pointZField.text = position.z !== undefined ? position.z : ""
                }
                Connections { target: trajectoryRoot; function onSelectedRowChanged() { pointPositionRow.refill() } }
                Text { text: suiteBackend.uiText("TRJ_EDIT_X"); color: window.muted; font.pixelSize: window.fs(10) }
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PP_AXIS");
                    id: pointXField
                    objectName: "pointXField"
                    Layout.preferredWidth: 70
                    color: window.textPrimary
                    background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                }
                Text { text: suiteBackend.uiText("TRJ_EDIT_Y"); color: window.muted; font.pixelSize: window.fs(10) }
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PP_AXIS");
                    id: pointYField
                    objectName: "pointYField"
                    Layout.preferredWidth: 70
                    color: window.textPrimary
                    background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                }
                Text { text: suiteBackend.uiText("TRJ_EDIT_Z"); color: window.muted; font.pixelSize: window.fs(10) }
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PP_AXIS");
                    id: pointZField
                    objectName: "pointZField"
                    Layout.preferredWidth: 70
                    color: window.textPrimary
                    background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PP_APPLY");
                    objectName: "pointMoveButton"
                    text: suiteBackend.uiText("TRJ_EDIT_APPLY")
                    onClicked: { suiteBackend.extras.setTrajectoryPointPosition(trajectoryRoot.selectedRow, pointXField.text, pointYField.text, pointZField.text); pointPositionRow.refill() }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 6
                Button { objectName: "orbitLeftButton"; text: "\u25C0"; ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TRJ_ORBIT_LEFT"); onClicked: suiteBackend.extras.rotateTrajectoryOrbit(-1, 0) }
                Button { objectName: "orbitRightButton"; text: "\u25B6"; ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TRJ_ORBIT_RIGHT"); onClicked: suiteBackend.extras.rotateTrajectoryOrbit(1, 0) }
                Button { objectName: "orbitUpButton"; text: "\u25B2"; ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TRJ_ORBIT_UP"); onClicked: suiteBackend.extras.rotateTrajectoryOrbit(0, 1) }
                Button { objectName: "orbitDownButton"; text: "\u25BC"; ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TRJ_ORBIT_DOWN"); onClicked: suiteBackend.extras.rotateTrajectoryOrbit(0, -1) }
            }
            PathViewer { Layout.fillWidth: true; view: suiteBackend.extras.trajectoryView }
            Dialog {
                id: exportWorkDialog
                anchors.centerIn: Overlay.overlay
                modal: true
                width: 380
                title: suiteBackend.uiText("DLG_EXPORT_WORK_TITLE")
                standardButtons: Dialog.Ok | Dialog.Cancel
                background: Rectangle { color: window.panel; radius: 16; border.width: 1; border.color: window.panelBorder }
                contentItem: ColumnLayout {
                    spacing: 8
                    Text { text: suiteBackend.uiText("DLG_EXPORT_WORK_LABEL"); color: window.muted }
                    TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SN_NAME");
                        id: workNameField
                        objectName: "workNameField"
                        Layout.fillWidth: true
                        color: window.textPrimary
                        background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                    }
                }
                onAccepted: suiteBackend.exportWork(workNameField.text)
            }
            Dialog {
                id: importWorkDialog
                anchors.centerIn: Overlay.overlay
                modal: true
                width: 380
                height: 360
                title: suiteBackend.uiText("DLG_IMPORT_WORK_TITLE")
                standardButtons: Dialog.Cancel
                background: Rectangle { color: window.panel; radius: 16; border.width: 1; border.color: window.panelBorder }
                contentItem: ColumnLayout {
                    spacing: 8
                    Text { text: suiteBackend.uiText("DLG_IMPORT_WORK_LABEL"); color: window.muted }
                    ListView {
                        objectName: "workFilesList"
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        spacing: 3
                        model: suiteBackend.workFiles
                        delegate: Rectangle {
                            required property var modelData
                            width: ListView.view.width
                            height: 30
                            radius: 6
                            color: window.panelAlt
                            Text { anchors.verticalCenter: parent.verticalCenter; anchors.left: parent.left; anchors.leftMargin: 8; text: modelData; color: window.textPrimary; font.pixelSize: window.fs(11) }
                            MouseArea { hoverEnabled: true; ToolTip.visible: containsMouse; ToolTip.delay: 600; ToolTip.text: suiteBackend.uiText("TIP_UI_WORKFILE"); anchors.fill: parent; onClicked: { importWorkDialog.close(); suiteBackend.importWork(modelData) } }
                            KeyTarget { objectName: "workFileKey"; name: modelData; onActivated: { importWorkDialog.close(); suiteBackend.importWork(modelData) } }
                        }
                    }
                }
            }
        }
    }

    Component {
        id: aiFamilyComponent
        ColumnLayout {
            width: contentLoader.width
            spacing: 12
            RowLayout {
                Layout.fillWidth: true
                Text { text: suiteBackend.uiText("HEADING_AI_FAMILY"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
                Item { Layout.fillWidth: true }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_GEN_REFRESH");
                    text: suiteBackend.aiFamilyRefreshing ? "..." : suiteBackend.uiText("BTN_REFRESH")
                    enabled: !suiteBackend.aiFamilyRefreshing
                    onClicked: suiteBackend.refreshAiFamily()
                }
            }
            Text {
                visible: suiteBackend.aiFamilyStatusText !== ""
                text: suiteBackend.aiFamilyStatusText
                color: window.muted
                font.pixelSize: window.fs(11)
            }
            Repeater {
                model: suiteBackend.aiFamilyGroups
                delegate: ColumnLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 6
                    RowLayout {
                        Layout.fillWidth: true
                        Text { text: modelData.title; color: window.muted; font.bold: true; font.pixelSize: window.fs(10) }
                        Item { Layout.fillWidth: true }
                        Rectangle {
                            radius: 9
                            implicitHeight: 20
                            implicitWidth: pillText.implicitWidth + 18
                            color: modelData.deviceConfigured ? "#123a4a" : window.panelAlt
                            Text { id: pillText; anchors.centerIn: parent; text: modelData.devicePill; color: modelData.deviceConfigured ? "#4fc3f7" : window.muted; font.bold: true; font.pixelSize: window.fs(9) }
                        }
                    }
                    Text {
                        visible: modelData.mismatchWarning !== ""
                        text: modelData.mismatchWarning
                        color: window.amber
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                        font.pixelSize: window.fs(10)
                    }
                    GridLayout {
                        columns: 2
                        columnSpacing: 8
                        rowSpacing: 8
                        Layout.fillWidth: true
                        Repeater {
                            model: modelData.projects
                            delegate: Card {
                                required property var modelData
                                Layout.preferredWidth: 360
                                Layout.preferredHeight: 46
                                RowLayout {
                                    anchors.fill: parent
                                    anchors.margins: 10
                                    ColumnLayout {
                                        spacing: 2
                                        Layout.fillWidth: true
                                        Text { textFormat: Text.PlainText; text: modelData.name; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                                        Text { text: modelData.meta; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(9) }
                                    }
                                    Text {
                                        text: modelData.statusText
                                        color: modelData.live === true ? window.green : (modelData.live === false ? "#ee6b80" : window.muted)
                                        font.bold: true
                                        font.pixelSize: window.fs(9)
                                    }
                                }
                            }
                        }
                    }
                    Text {
                        visible: modelData.projects.length === 0
                        text: suiteBackend.uiText("MSG_ES_NONE")
                        color: "#556070"
                        font.pixelSize: window.fs(10)
                    }
                    Text { text: modelData.countText; color: "#556070"; font.pixelSize: window.fs(9) }
                }
            }
            Item { Layout.fillHeight: true }
        }
    }

    Component {
        id: adminClientsComponent
        ColumnLayout {
            width: contentLoader.width
            height: contentLoader.height
            spacing: 10
            Text { text: suiteBackend.uiText("HEADING_ADMIN_CLIENTS"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
            Text { text: suiteBackend.adminClientsStatusText; color: window.muted; font.pixelSize: window.fs(11) }
            RowLayout {
                visible: suiteBackend.adminClientsShowStats
                spacing: 10
                Card {
                    Layout.preferredWidth: 140
                    Layout.preferredHeight: 60
                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 2
                        Text { text: suiteBackend.uiText("LBL_CLIENTS_STAT_CONNECTED"); color: window.muted; font.pixelSize: window.fs(9); font.bold: true }
                        Text { text: suiteBackend.adminClientsConnectedCount; color: window.textPrimary; font.pixelSize: window.fs(20); font.bold: true }
                    }
                    ToolTip.visible: clientsStatHoverConnected.hovered
                    ToolTip.text: suiteBackend.uiText("TIP_CLIENTS_STAT_CONNECTED")
                    HoverHandler { id: clientsStatHoverConnected }
                }
                Card {
                    Layout.preferredWidth: 140
                    Layout.preferredHeight: 60
                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 2
                        Text { text: suiteBackend.uiText("LBL_CLIENTS_STAT_ADMINS"); color: window.muted; font.pixelSize: window.fs(9); font.bold: true }
                        Text { text: suiteBackend.adminClientsAdminCount; color: window.textPrimary; font.pixelSize: window.fs(20); font.bold: true }
                    }
                    ToolTip.visible: clientsStatHoverAdmins.hovered
                    ToolTip.text: suiteBackend.uiText("TIP_CLIENTS_STAT_ADMINS")
                    HoverHandler { id: clientsStatHoverAdmins }
                }
            }
            Text {
                // Same real unconditional behavior as
                // the former admin_clients panel's _rebuild(): shown
                // whenever the list is empty, whatever the reason
                // (no active server / not admin / genuinely zero
                // clients) - the status text above already explains why.
                visible: suiteBackend.adminClientsRows.length === 0
                text: suiteBackend.uiText("MSG_CLIENTS_NONE")
                color: "#556070"
                font.pixelSize: window.fs(11)
            }
            ListView {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredHeight: 120
                clip: true
                model: suiteBackend.adminClientsRows
                spacing: 4
                delegate: Card {
                    required property var modelData
                    width: ListView.view.width
                    height: 42
                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 10
                        Rectangle {
                            width: 24; height: 24; radius: 12
                            color: modelData.isAdmin ? "#123a1c" : "#0e2a3a"
                            Text { anchors.centerIn: parent; text: modelData.isAdmin ? "A" : "U"; color: modelData.isAdmin ? window.green : "#38bdf8"; font.bold: true; font.pixelSize: window.fs(10) }
                        }
                        ColumnLayout {
                            spacing: 2
                            Layout.fillWidth: true
                            Text { textFormat: Text.PlainText; text: modelData.username; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                            Text { textFormat: Text.PlainText; text: modelData.address; color: "#556070"; font.family: "Cascadia Mono"; font.pixelSize: window.fs(9) }
                        }
                        Text { text: modelData.roleLabel; color: modelData.isAdmin ? window.green : "#38bdf8"; font.bold: true; font.pixelSize: window.fs(9); ToolTip.visible: roleHover.hovered; ToolTip.text: suiteBackend.uiText("TIP_CLIENTS_ROLE"); HoverHandler { id: roleHover } }
                        Text { text: modelData.duration; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(9); ToolTip.visible: sinceHover.hovered; ToolTip.text: suiteBackend.uiText("TIP_CLIENTS_SINCE"); HoverHandler { id: sinceHover } }
                        Text { text: "●"; color: modelData.connected ? window.green : "#ee6b80"; font.pixelSize: window.fs(10) }
                    }
                }
            }
            Text { text: suiteBackend.uiText("CONNECTIONS_TITLE"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(14) }
            Text { text: suiteBackend.uiText("CONNECTIONS_DESC"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
            Text { visible: suiteBackend.connectionHistoryStatus !== ""; text: suiteBackend.connectionHistoryStatus; color: "#ee6b80"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
            Text { text: suiteBackend.uiText("CONNECTIONS_CLIENTS_TITLE"); color: window.muted; font.pixelSize: window.fs(9); font.bold: true }
            Text { visible: suiteBackend.connectionHistoryStatus === "" && suiteBackend.connectionClientRows.length === 0; text: suiteBackend.uiText("CONNECTIONS_CLIENTS_NONE"); color: "#556070"; font.pixelSize: window.fs(11) }
            ListView {
                objectName: "connectionClientList"
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredHeight: 110
                clip: true
                model: suiteBackend.connectionClientRows
                spacing: 4
                delegate: Card {
                    required property var modelData
                    width: ListView.view.width
                    height: 42
                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 10
                        ColumnLayout {
                            spacing: 2
                            Layout.fillWidth: true
                            Text { text: modelData.who; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11); elide: Text.ElideRight; Layout.fillWidth: true }
                            Text { textFormat: Text.PlainText; text: modelData.detail; color: "#556070"; font.pixelSize: window.fs(9); elide: Text.ElideRight; Layout.fillWidth: true }
                        }
                        Text { visible: modelData.twoFactor; text: "2FA"; color: window.green; font.bold: true; font.pixelSize: window.fs(9) }
                        Text { text: modelData.sessions; color: modelData.active ? window.green : window.muted; font.pixelSize: window.fs(9) }
                        Text { text: modelData.logins; color: window.muted; font.pixelSize: window.fs(9) }
                        Text { text: modelData.lastSeen; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(9) }
                    }
                }
            }
            Text { text: suiteBackend.uiText("CONNECTIONS_EVENTS_TITLE"); color: window.muted; font.pixelSize: window.fs(9); font.bold: true }
            Text { visible: suiteBackend.connectionHistoryStatus === "" && suiteBackend.connectionEventRows.length === 0; text: suiteBackend.uiText("CONNECTIONS_EVENTS_NONE"); color: "#556070"; font.pixelSize: window.fs(11) }
            ListView {
                objectName: "connectionEventList"
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredHeight: 110
                clip: true
                model: suiteBackend.connectionEventRows
                spacing: 2
                delegate: RowLayout {
                    required property var modelData
                    width: ListView.view.width
                    spacing: 8
                    Text { text: modelData.action; color: modelData.failure ? "#ee6b80" : window.textPrimary; font.bold: modelData.failure; font.pixelSize: window.fs(10) }
                    Text { textFormat: Text.PlainText; text: modelData.detail; color: "#556070"; font.pixelSize: window.fs(10); elide: Text.ElideRight; Layout.fillWidth: true }
                    Text { text: modelData.ago; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(9) }
                }
            }
        }
    }

    Component {
        id: adminLogsComponent
        ColumnLayout {
            width: contentLoader.width
            height: contentLoader.height
            spacing: 8
            RowLayout {
                Layout.fillWidth: true
                Text { text: suiteBackend.uiText("HEADING_ADMIN_LOGS"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
                Item { Layout.fillWidth: true }
                // the copy button of the log: an icon of two sheets that puts every line on the clipboard (through a hidden text box, which can copy)
                Rectangle {
                    id: copyIconButton
                    property bool copied: false
                    Layout.preferredWidth: 36
                    Layout.preferredHeight: 32
                    radius: 8
                    color: copyIconMouse.containsMouse ? "#1b3c52" : "#102a3b"
                    border.width: 1
                    border.color: copyIconButton.copied ? "#5df0c4" : "#264966"
                    Item {
                        anchors.centerIn: parent
                        width: 18; height: 18
                        Rectangle { x: 6; y: 0; width: 11; height: 12; radius: 2; color: "transparent"; border.width: 1.6; border.color: copyIconButton.copied ? "#5df0c4" : "#9fd8e3" }
                        Rectangle { x: 1; y: 5; width: 11; height: 12; radius: 2; color: copyIconMouse.containsMouse ? "#1b3c52" : "#102a3b"; border.width: 1.6; border.color: copyIconButton.copied ? "#5df0c4" : "#9fd8e3" }
                    }
                    function copyLines() {
                        copyHelper.text = suiteBackend.adminLogsLines.join("\n")
                        copyHelper.selectAll(); copyHelper.copy(); copyHelper.deselect()
                        copyIconButton.copied = true; copiedTimer.restart()
                    }
                    TextEdit { id: copyHelper; visible: false }
                    Timer { id: copiedTimer; interval: 1400; onTriggered: copyIconButton.copied = false }
                    MouseArea { ToolTip.visible: containsMouse; ToolTip.delay: 600; ToolTip.text: suiteBackend.uiText("TIP_UI_COPYLOG");
                        id: copyIconMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: copyIconButton.copyLines()
                    }
                    KeyTarget { objectName: "copyLogKey"; radius: 8; name: suiteBackend.uiText("TIP_UI_COPYLOG"); onActivated: copyIconButton.copyLines() }
                }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_LG_CLEAR"); text: suiteBackend.uiText("COMMON_CLEAR"); onClicked: suiteBackend.clearAdminLogs() }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_LG_PAUSE"); text: suiteBackend.adminLogsLive ? suiteBackend.uiText("COMMON_PAUSE") : suiteBackend.uiText("BTN_RESUME"); onClicked: suiteBackend.toggleAdminLogsLive() }
            }
            Text { text: suiteBackend.adminLogsStatusText; color: window.muted; font.pixelSize: window.fs(11) }
            RowLayout {
                Layout.fillWidth: true
                spacing: 6
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_LG_SEARCH");
                    placeholderText: suiteBackend.uiText("LOGS_SEARCH_PLACEHOLDER")
                    color: window.textPrimary
                    Layout.preferredWidth: 260
                    background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                    onTextChanged: suiteBackend.setAdminLogsSearch(text)
                }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_LG_ALLTAGS");
                    text: suiteBackend.uiText("LOGS_ALL_TAGS")
                    checkable: true
                    checked: suiteBackend.adminLogsTagFilter === ""
                    onClicked: suiteBackend.setAdminLogsTagFilter("")
                }
                Repeater {
                    model: suiteBackend.adminLogsTags
                    delegate: Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_LG_TAG");
                        required property string modelData
                        text: modelData
                        checkable: true
                        checked: suiteBackend.adminLogsTagFilter === modelData
                        onClicked: suiteBackend.setAdminLogsTagFilter(modelData)
                    }
                }
            }
            ListView {
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                model: suiteBackend.adminLogsLines
                delegate: Text {
                    required property string modelData
                    width: ListView.view.width
                    textFormat: Text.PlainText
                    text: modelData
                    color: window.muted
                    font.family: "Cascadia Mono"
                    font.pixelSize: window.fs(10)
                    wrapMode: Text.WrapAnywhere
                }
            }
        }
    }

    Component {
        id: adminServerComponent
        Flickable {
            width: contentLoader.width
            height: contentLoader.height
            contentWidth: width
            contentHeight: adminServerColumn.implicitHeight
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar {}
        ColumnLayout {
            id: adminServerColumn
            width: parent.width - 12
            spacing: 12
            Text { text: suiteBackend.uiText("HEADING_ADMIN_SERVER"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
            Text { text: suiteBackend.adminServerStatusText; color: window.muted; font.pixelSize: window.fs(11) }
            Card {
                visible: suiteBackend.adminServerInfoVisible
                Layout.fillWidth: true
                Layout.preferredHeight: 80
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: 6
                    RowLayout {
                        Text { text: suiteBackend.adminServerProduct; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        Item { Layout.fillWidth: true }
                        Text { text: suiteBackend.adminServerVersion; color: "#556070"; font.family: "Cascadia Mono"; font.pixelSize: window.fs(9) }
                    }
                    RowLayout {
                        spacing: 24
                        ColumnLayout {
                            spacing: 1
                            Text { text: suiteBackend.uiText("LBL_ADMIN_SERVER_STAT_UPTIME"); color: window.muted; font.pixelSize: window.fs(8) }
                            Text { text: suiteBackend.adminServerUptime; color: window.textPrimary; font.family: "Cascadia Mono"; font.bold: true; font.pixelSize: window.fs(11) }
                        }
                        ColumnLayout {
                            spacing: 1
                            Text { text: suiteBackend.uiText("COMMON_CONTROLLERS"); color: window.muted; font.pixelSize: window.fs(8) }
                            Text { text: suiteBackend.adminServerControllerCount; color: window.textPrimary; font.family: "Cascadia Mono"; font.bold: true; font.pixelSize: window.fs(11) }
                        }
                        ColumnLayout {
                            spacing: 1
                            Text { text: suiteBackend.uiText("COMMON_ROBOTS"); color: window.muted; font.pixelSize: window.fs(8) }
                            Text { text: suiteBackend.adminServerRobotCount; color: window.textPrimary; font.family: "Cascadia Mono"; font.bold: true; font.pixelSize: window.fs(11) }
                        }
                        ColumnLayout {
                            spacing: 1
                            Text { text: suiteBackend.uiText("LBL_ADMIN_SERVER_STAT_HOST"); color: window.muted; font.pixelSize: window.fs(8) }
                            Text { text: suiteBackend.adminServerHost; color: window.textPrimary; font.family: "Cascadia Mono"; font.bold: true; font.pixelSize: window.fs(11) }
                        }
                    }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 6
                Text { text: suiteBackend.adminServerPortLabel; color: window.muted; font.pixelSize: window.fs(11) }
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_PORT");
                    id: portField
                    text: suiteBackend.adminServerPendingPortText
                    color: window.textPrimary
                    Layout.preferredWidth: 100
                    background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_PORT_SAVE"); text: suiteBackend.uiText("COMMON_SAVE"); onClicked: { var port = portField.text; window.requestConfirm(suiteBackend.uiText("COMMON_SAVE"), suiteBackend.uiText("MSG_CONFIRM_SERVER_PORT").replace("{port}", port), function() { suiteBackend.saveAdminServerPort(port) }, suiteBackend.uiText("COMMON_SAVE")) } }
            }
            Text {
                text: suiteBackend.uiText("MSG_ADMIN_SERVER_PORT_NOTE")
                color: window.amber
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
                font.pixelSize: window.fs(10)
            }
            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_RESTART");
                id: restartButton
                text: suiteBackend.uiText("BTN_RESTART_SERVER")
                onClicked: window.requestConfirm(
                    suiteBackend.uiText("TITLE_RESTART_SERVER"),
                    suiteBackend.uiText("MSG_ADMIN_SERVER_RESTART_CONFIRM"),
                    function() { suiteBackend.restartAdminServer() })
                contentItem: Text { text: restartButton.text; color: "#ee6b80"; horizontalAlignment: Text.AlignHCenter }
            }
            Card {
                visible: suiteBackend.securityView.available === true
                objectName: "securityCard"
                Layout.fillWidth: true
                Layout.preferredHeight: securityColumn.implicitHeight + 24
                ColumnLayout {
                    id: securityColumn
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.margins: 12
                    spacing: 8
                    Text { text: suiteBackend.uiText("HEADING_ADMIN_SECURITY"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                    Text { visible: suiteBackend.securityWarning !== ""; text: suiteBackend.securityWarning; color: window.amber; wrapMode: Text.WordWrap; Layout.fillWidth: true; font.pixelSize: window.fs(10) }
                    Text { visible: suiteBackend.securityError !== ""; text: suiteBackend.securityError; color: "#ee6b80"; wrapMode: Text.WordWrap; Layout.fillWidth: true; font.pixelSize: window.fs(10); font.bold: true }
                    Text { visible: suiteBackend.securityMessage !== ""; text: suiteBackend.securityMessage; color: window.green; wrapMode: Text.WordWrap; Layout.fillWidth: true; font.pixelSize: window.fs(10); font.bold: true }
                    Text { text: suiteBackend.uiText("LBL_SECURITY_AI"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                    ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_AI_ACCESS");
                        objectName: "securityAiCombo"
                        Layout.fillWidth: true
                        model: suiteBackend.securityAiOptions
                        textRole: "label"
                        valueRole: "value"
                        enabled: !suiteBackend.securityView.aiLocked
                        currentIndex: Math.max(0, indexOfValue(suiteBackend.securityView.aiValue))
                        onActivated: suiteBackend.setAiAccess(currentValue)
                    }
                    Text { text: suiteBackend.securityView.aiSource; color: "#556070"; font.pixelSize: window.fs(9) }
                    CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_INFO_AUTH");
                        objectName: "securityInfoBox"
                        text: suiteBackend.uiText("LBL_SECURITY_INFO")
                        palette.windowText: window.textPrimary
                        enabled: !suiteBackend.securityView.infoLocked
                        checked: suiteBackend.securityView.infoValue === true
                        onClicked: {
                            var wanted = checked
                            checked = Qt.binding(function() { return suiteBackend.securityView.infoValue === true })
                            if (suiteBackend.infoAuthNeedsConfirmation(wanted))
                                window.requestConfirm(suiteBackend.uiText("TITLE_SECURITY_INFO_OFF"), suiteBackend.uiText("MSG_SECURITY_INFO_OFF_CONFIRM"), function() { suiteBackend.setInfoAuth(false) })
                            else
                                suiteBackend.setInfoAuth(wanted)
                        }
                    }
                    Text { text: suiteBackend.securityView.infoSource; color: "#556070"; font.pixelSize: window.fs(9) }
                    CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_TLS_ENABLED");
                        id: tlsBox
                        objectName: "securityTlsBox"
                        text: suiteBackend.uiText("LBL_SECURITY_TLS")
                        palette.windowText: window.textPrimary
                        enabled: !suiteBackend.securityView.tlsLocked
                        checked: suiteBackend.securityView.tlsEnabled === true
                    }
                    TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_TLS_CERT");
                        id: tlsCertField
                        objectName: "securityTlsCert"
                        Layout.fillWidth: true
                        enabled: !suiteBackend.securityView.tlsLocked
                        placeholderText: suiteBackend.uiText("PH_SECURITY_TLS_CERT")
                        text: suiteBackend.securityView.tlsCert
                        color: window.textPrimary
                        background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                    }
                    TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_TLS_KEY");
                        id: tlsKeyField
                        objectName: "securityTlsKey"
                        Layout.fillWidth: true
                        enabled: !suiteBackend.securityView.tlsLocked
                        placeholderText: suiteBackend.uiText("PH_SECURITY_TLS_KEY")
                        text: suiteBackend.securityView.tlsKey
                        color: window.textPrimary
                        background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                    }
                    RowLayout {
                        spacing: 8
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_TLS_SAVE"); objectName: "securityTlsSave"; text: suiteBackend.uiText("COMMON_SAVE"); enabled: !suiteBackend.securityView.tlsLocked; onClicked: {
                            var wantedTls = tlsBox.checked
                            if (suiteBackend.tlsNeedsConfirmation(wantedTls))
                                window.requestConfirm(suiteBackend.uiText("TITLE_SECURITY_TLS_OFF"), suiteBackend.uiText("MSG_SECURITY_TLS_OFF_CONFIRM"), function() { suiteBackend.saveTlsOptions(wantedTls, tlsCertField.text, tlsKeyField.text) })
                            else
                                suiteBackend.saveTlsOptions(wantedTls, tlsCertField.text, tlsKeyField.text)
                        } }
                        Text { text: suiteBackend.securityView.tlsSource; color: "#556070"; font.pixelSize: window.fs(9) }
                    }
                    Text { text: suiteBackend.uiText("LBL_SECURITY_TLS_FINGERPRINT") + ": " + suiteBackend.securityView.tlsFingerprint; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(9); wrapMode: Text.WrapAnywhere; Layout.fillWidth: true }
                    Text { text: suiteBackend.securityView.tlsStatus; color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    ColumnLayout {
                        visible: suiteBackend.securityView.bleAvailable === true
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_SECURITY_BLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_BLE_MODE");
                            id: bleModeCombo
                            objectName: "securityBleCombo"
                            Layout.fillWidth: true
                            model: suiteBackend.securityBleModes
                            textRole: "label"
                            valueRole: "value"
                            enabled: !suiteBackend.securityView.bleModeLocked
                            currentIndex: Math.max(0, indexOfValue(suiteBackend.securityView.bleMode))
                            onActivated: {
                                var mode = currentValue
                                currentIndex = Qt.binding(function() { return Math.max(0, indexOfValue(suiteBackend.securityView.bleMode)) })
                                var encrypted = suiteBackend.securityView.bleEncryption === true
                                if (suiteBackend.bleNeedsConfirmation(mode, encrypted))
                                    window.requestConfirm(suiteBackend.uiText("TITLE_SECURITY_BLE_UNENCRYPTED"), suiteBackend.uiText("MSG_SECURITY_BLE_UNENCRYPTED_CONFIRM"), function() { suiteBackend.setBleOptions(mode, encrypted) })
                                else
                                    suiteBackend.setBleOptions(mode, encrypted)
                            }
                        }
                        Text { text: suiteBackend.securityView.bleModeSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_BLE_ENCRYPT");
                            objectName: "securityBleEncryptionBox"
                            text: suiteBackend.uiText("LBL_SECURITY_BLE_ENCRYPTION")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.bleEncryptionLocked
                            checked: suiteBackend.securityView.bleEncryption === true
                            onClicked: {
                                var wanted = checked
                                checked = Qt.binding(function() { return suiteBackend.securityView.bleEncryption === true })
                                var mode = suiteBackend.securityView.bleMode
                                if (suiteBackend.bleNeedsConfirmation(mode, wanted))
                                    window.requestConfirm(suiteBackend.uiText("TITLE_SECURITY_BLE_UNENCRYPTED"), suiteBackend.uiText("MSG_SECURITY_BLE_UNENCRYPTED_CONFIRM"), function() { suiteBackend.setBleOptions(mode, wanted) })
                                else
                                    suiteBackend.setBleOptions(mode, wanted)
                            }
                        }
                        Text { text: suiteBackend.securityView.bleEncryptionSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { text: suiteBackend.securityView.bleRunning; color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    }
                    ColumnLayout {
                        visible: suiteBackend.securityView.mqttAvailable === true
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_SECURITY_MQTT"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_MQTT_MODE");
                            id: mqttModeCombo
                            objectName: "securityMqttCombo"
                            Layout.fillWidth: true
                            model: suiteBackend.securityMqttModes
                            textRole: "label"
                            valueRole: "value"
                            enabled: !suiteBackend.securityView.mqttModeLocked
                            currentIndex: Math.max(0, indexOfValue(suiteBackend.securityView.mqttMode))
                        }
                        Text { text: suiteBackend.securityView.mqttModeSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_MQTT_URL");
                            id: mqttUrlField
                            objectName: "securityMqttUrl"
                            Layout.fillWidth: true
                            placeholderText: suiteBackend.uiText("PH_SECURITY_MQTT_URL")
                            text: suiteBackend.securityView.mqttUrl
                            color: window.textPrimary
                            background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                        }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_MQTT_PREFIX");
                            id: mqttPrefixField
                            objectName: "securityMqttPrefix"
                            Layout.fillWidth: true
                            placeholderText: suiteBackend.uiText("PH_SECURITY_MQTT_PREFIX")
                            text: suiteBackend.securityView.mqttPrefix
                            color: window.textPrimary
                            background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                        }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_MQTT_USER");
                            id: mqttUserField
                            objectName: "securityMqttUser"
                            Layout.fillWidth: true
                            placeholderText: suiteBackend.uiText("PH_SECURITY_MQTT_USER")
                            text: suiteBackend.securityView.mqttUser
                            color: window.textPrimary
                            background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                        }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_MQTT_CMDUSER");
                            id: mqttCommandUserField
                            objectName: "securityMqttCommandUser"
                            Layout.fillWidth: true
                            placeholderText: suiteBackend.uiText("PH_SECURITY_MQTT_COMMAND_USER")
                            text: suiteBackend.securityView.mqttCommandUser
                            color: window.textPrimary
                            background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                        }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_MQTT_PASSWORDS"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_MQTT_SAVE");
                            objectName: "securityMqttSave"
                            text: suiteBackend.uiText("COMMON_SAVE")
                            onClicked: {
                                var mode = mqttModeCombo.currentValue
                                var url = mqttUrlField.text, prefix = mqttPrefixField.text, user = mqttUserField.text, commandUser = mqttCommandUserField.text
                                if (suiteBackend.mqttNeedsConfirmation(mode))
                                    window.requestConfirm(suiteBackend.uiText("TITLE_SECURITY_MQTT_COMMANDS"), suiteBackend.uiText("MSG_SECURITY_MQTT_COMMANDS_CONFIRM"), function() { suiteBackend.saveMqttOptions(mode, url, prefix, user, commandUser) })
                                else
                                    suiteBackend.saveMqttOptions(mode, url, prefix, user, commandUser)
                            }
                        }
                        Text { text: suiteBackend.securityView.mqttRunning; color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    }
                    ColumnLayout {
                        visible: suiteBackend.securityView.voiceAvailable === true
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_SECURITY_VOICE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_VOICE_HEARD");
                            id: voiceHeardBox
                            objectName: "securityVoiceHeardBox"
                            text: suiteBackend.uiText("LBL_SECURITY_VOICE_HEARD")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.voiceHeardLocked
                            checked: suiteBackend.securityView.voiceHeard === true
                        }
                        Text { text: suiteBackend.securityView.voiceHeardSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_VOICE_CONFIDENCE"); color: window.textPrimary; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_VOICE_CONF");
                            id: voiceConfidenceField
                            objectName: "securityVoiceConfidence"
                            Layout.fillWidth: true
                            enabled: !suiteBackend.securityView.voiceConfidenceLocked
                            text: suiteBackend.securityView.voiceConfidence
                            color: window.textPrimary
                            background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                        }
                        Text { text: suiteBackend.securityView.voiceConfidenceSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_VOICE_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_VOICE_SAVE");
                            objectName: "securityVoiceSave"
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: !(suiteBackend.securityView.voiceHeardLocked && suiteBackend.securityView.voiceConfidenceLocked)
                            onClicked: {
                                var heard = voiceHeardBox.checked, confidence = voiceConfidenceField.text
                                if (suiteBackend.voiceNeedsConfirmation(heard, confidence))
                                    window.requestConfirm(suiteBackend.uiText("TITLE_SECURITY_VOICE"), suiteBackend.uiText("MSG_SECURITY_VOICE_CONFIRM"), function() { suiteBackend.saveVoiceOptions(heard, confidence) })
                                else
                                    suiteBackend.saveVoiceOptions(heard, confidence)
                            }
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.securityView.robotsAvailable === true
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_SECURITY_ROBOTS"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_ROBOTS_ENABLE");
                            id: robotsAllowEnableBox
                            objectName: "securityRobotsAllowEnableBox"
                            text: suiteBackend.uiText("LBL_SECURITY_ROBOTS_ENABLE")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.robotsAllowEnableLocked
                            checked: suiteBackend.securityView.robotsAllowEnable === true
                        }
                        Text { text: suiteBackend.securityView.robotsAllowEnableSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_ROBOTS_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_ROBOTS_SAVE");
                            objectName: "securityRobotsSave"
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: !suiteBackend.securityView.robotsAllowEnableLocked
                            onClicked: {
                                var allow = robotsAllowEnableBox.checked
                                if (suiteBackend.robotsNeedsConfirmation(allow))
                                    window.requestConfirm(suiteBackend.uiText("TITLE_SECURITY_ROBOTS"), suiteBackend.uiText("MSG_SECURITY_ROBOTS_CONFIRM"), function() { suiteBackend.saveRobotsOptions(allow) })
                                else
                                    suiteBackend.saveRobotsOptions(allow)
                            }
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.securityView.authAvailable === true
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_SECURITY_AUTH"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_AUTH_ALG");
                            id: authAlgorithmCombo
                            objectName: "securityAuthAlgorithmCombo"
                            Layout.fillWidth: true
                            model: [
                                { "label": suiteBackend.uiText("LBL_SECURITY_AUTH_HS256"), "value": "HS256" },
                                { "label": suiteBackend.uiText("LBL_SECURITY_AUTH_EDDSA"), "value": "EdDSA" }
                            ]
                            textRole: "label"
                            valueRole: "value"
                            enabled: !suiteBackend.securityView.authAlgorithmLocked
                            currentIndex: Math.max(0, indexOfValue(suiteBackend.securityView.authAlgorithm))
                        }
                        Text { text: suiteBackend.securityView.authAlgorithmSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_AUTH_HS256");
                            id: authAcceptBox
                            objectName: "securityAuthAcceptBox"
                            text: suiteBackend.uiText("LBL_SECURITY_AUTH_ACCEPT_HS256")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.authAcceptHs256Locked
                            checked: suiteBackend.securityView.authAcceptHs256 === true
                        }
                        Text { text: suiteBackend.securityView.authAcceptHs256Source; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_AUTH_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        RowLayout {
                            spacing: 6
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_AUTH_SAVE");
                                objectName: "securityAuthSave"
                                text: suiteBackend.uiText("COMMON_SAVE")
                                enabled: !(suiteBackend.securityView.authAlgorithmLocked && suiteBackend.securityView.authAcceptHs256Locked)
                                onClicked: {
                                    var algorithm = authAlgorithmCombo.currentValue
                                    var accept = authAcceptBox.checked
                                    if (suiteBackend.authNeedsConfirmation(accept))
                                        window.requestConfirm(suiteBackend.uiText("TITLE_SECURITY_AUTH"), suiteBackend.uiText("MSG_SECURITY_AUTH_CONFIRM"), function() { suiteBackend.saveAuthOptions(algorithm, accept) })
                                    else
                                        suiteBackend.saveAuthOptions(algorithm, accept)
                                }
                            }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_AUTH_ROTATE");
                                objectName: "securityAuthRotate"
                                visible: suiteBackend.securityView.authAlgorithm === "EdDSA"
                                text: suiteBackend.uiText("BTN_SECURITY_AUTH_ROTATE")
                                onClicked: window.requestConfirm(suiteBackend.uiText("TITLE_SECURITY_AUTH"), suiteBackend.uiText("MSG_SECURITY_AUTH_ROTATE_CONFIRM"), function() { suiteBackend.rotateAuthKey() })
                            }
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.securityView.healthAvailable === true
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_SECURITY_HEALTH"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_HEALTH_OPEN");
                            id: healthOpenBox
                            objectName: "securityHealthOpenBox"
                            text: suiteBackend.uiText("LBL_SECURITY_HEALTH_OPEN")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.healthOpenLocked
                            checked: suiteBackend.securityView.healthOpen === true
                        }
                        Text { text: suiteBackend.securityView.healthOpenSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_HEALTH_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_HEALTH_SAVE");
                            objectName: "securityHealthSave"
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: !suiteBackend.securityView.healthOpenLocked
                            onClicked: {
                                var open = healthOpenBox.checked
                                if (suiteBackend.healthNeedsConfirmation(open))
                                    window.requestConfirm(suiteBackend.uiText("TITLE_SECURITY_HEALTH"), suiteBackend.uiText("MSG_SECURITY_HEALTH_CONFIRM"), function() { suiteBackend.saveHealthOptions(open) })
                                else
                                    suiteBackend.saveHealthOptions(open)
                            }
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.securityView.safetyAvailable === true
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_SECURITY_STOP"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_STOP_PUBLISH");
                            id: safetyPublishBox
                            objectName: "securitySafetyPublishBox"
                            text: suiteBackend.uiText("LBL_SECURITY_STOP_PUBLISH")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.safetyPublishStopLocked
                            checked: suiteBackend.securityView.safetyPublishStop === true
                        }
                        Text { text: suiteBackend.securityView.safetyPublishStopSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_STOP_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_STOP_LATCH");
                            id: safetyLatchBox
                            objectName: "securitySafetyLatchBox"
                            visible: suiteBackend.securityView.safetyLatchAvailable === true
                            text: suiteBackend.uiText("LBL_SECURITY_LATCH")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.safetyLatchStopLocked
                            checked: suiteBackend.securityView.safetyLatchStop === true
                        }
                        Text { visible: suiteBackend.securityView.safetyLatchAvailable === true; text: suiteBackend.securityView.safetyLatchStopSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { visible: suiteBackend.securityView.safetyLatchAvailable === true; text: suiteBackend.uiText("LBL_SECURITY_LATCH_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_FRAM");
                            id: safetyFramBox
                            objectName: "securitySafetyFramBox"
                            visible: suiteBackend.securityView.safetyFramAvailable === true
                            text: suiteBackend.uiText("LBL_SECURITY_FRAMOP")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.safetyFramEraseLocked
                            checked: suiteBackend.securityView.safetyFramErase === true
                        }
                        Text { visible: suiteBackend.securityView.safetyFramAvailable === true; text: suiteBackend.securityView.safetyFramEraseSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { visible: suiteBackend.securityView.safetyFramAvailable === true; text: suiteBackend.uiText("LBL_SECURITY_FRAMOP_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        RowLayout {
                            visible: suiteBackend.securityView.safetyEstopWatchAvailable === true
                            spacing: 8
                            Text { text: suiteBackend.uiText("LBL_SECURITY_ESTOP_WATCH"); color: window.textPrimary; font.pixelSize: window.fs(10) }
                            TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_ESTOP_WATCH");
                                id: safetyEstopWatchField
                                objectName: "securitySafetyEstopWatchField"
                                Layout.preferredWidth: 90
                                text: suiteBackend.securityView.safetyEstopWatchText
                                placeholderText: "0"
                                enabled: !suiteBackend.securityView.safetyEstopWatchLocked
                                inputMethodHints: Qt.ImhDigitsOnly
                            }
                        }
                        Text { visible: suiteBackend.securityView.safetyEstopWatchAvailable === true; text: suiteBackend.securityView.safetyEstopWatchSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { visible: suiteBackend.securityView.safetyEstopWatchAvailable === true; text: suiteBackend.uiText("LBL_SECURITY_ESTOP_WATCH_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text {
                            objectName: "securitySafetyEstopWatchInvalid"
                            visible: suiteBackend.securityView.safetyEstopWatchAvailable === true && !suiteBackend.estopWatchTextValid(safetyEstopWatchField.text)
                            text: suiteBackend.uiText("LBL_SECURITY_ESTOP_WATCH_INVALID"); color: window.amber; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true
                        }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_STOPOPT_SAVE");
                            objectName: "securitySafetySave"
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: (!suiteBackend.securityView.safetyPublishStopLocked || suiteBackend.securityView.safetyLatchAvailable === true || suiteBackend.securityView.safetyFramAvailable === true || suiteBackend.securityView.safetyEstopWatchAvailable === true) && suiteBackend.estopWatchTextValid(safetyEstopWatchField.text)
                            onClicked: {
                                var publish = safetyPublishBox.checked
                                var fram = safetyFramBox.checked
                                var watch = safetyEstopWatchField.text
                                var latch = safetyLatchBox.checked
                                var ask = suiteBackend.safetyConfirmation(fram, watch, latch)
                                if (ask.title !== undefined)
                                    window.requestConfirm(ask.title, ask.text, function() { suiteBackend.saveSafetyOptions(publish, fram, watch, latch) })
                                else
                                    suiteBackend.saveSafetyOptions(publish, fram, watch, latch)
                            }
                        }
                        ColumnLayout {
                            objectName: "securityStopSigning"
                            visible: suiteBackend.securityView.safetySignAvailable === true
                            Layout.fillWidth: true
                            spacing: 6
                            CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_STOPSIGN");
                                id: stopSignBox
                                objectName: "securityStopSignBox"
                                text: suiteBackend.uiText("LBL_SECURITY_STOPSIGN")
                                palette.windowText: window.textPrimary
                                enabled: !suiteBackend.securityView.safetySignExternal
                                checked: suiteBackend.securityView.safetySignStop === true
                            }
                            Text { text: suiteBackend.securityView.safetySignSource; color: "#556070"; font.pixelSize: window.fs(9) }
                            Text { text: suiteBackend.uiText("LBL_SECURITY_STOPSIGN_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            Text { visible: suiteBackend.securityView.safetySignExternal === true; text: suiteBackend.uiText("LBL_SECURITY_STOPSIGN_EXTERNAL"); color: window.amber; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            Text { visible: suiteBackend.securityView.safetySignExternal !== true; text: suiteBackend.uiText(suiteBackend.securityView.safetySignKeyStored === true ? "LBL_SECURITY_STOPSIGN_STORED" : "LBL_SECURITY_STOPSIGN_NONE"); color: "#556070"; font.pixelSize: window.fs(9) }
                            RowLayout {
                                visible: suiteBackend.securityView.safetySignExternal !== true
                                spacing: 8
                                Text { text: suiteBackend.uiText("LBL_SECURITY_STOPSIGN_KEY"); color: window.textPrimary; font.pixelSize: window.fs(10) }
                                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_STOPKEY");
                                    id: stopKeyField
                                    objectName: "securityStopKeyField"
                                    Layout.preferredWidth: 260
                                    echoMode: pwEye3.revealed ? TextInput.Normal : TextInput.Password
                                    rightPadding: 44
                                    EyeButton { id: pwEye3 }
                                    inputMethodHints: Qt.ImhSensitiveData | Qt.ImhNoPredictiveText
                                    maximumLength: 256
                                }
                            }
                            Text { visible: !suiteBackend.stopKeyTextValid(stopKeyField.text); text: suiteBackend.uiText("LBL_SECURITY_STOPSIGN_INVALID"); color: window.amber; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            Text { visible: suiteBackend.securityView.safetySignExternal !== true; text: suiteBackend.uiText("LBL_SECURITY_STOPSIGN_HTTPS"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            RowLayout {
                                visible: suiteBackend.securityView.safetySignExternal !== true
                                spacing: 8
                                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_STOPSIGN_SAVE");
                                    objectName: "securityStopSignSave"
                                    text: suiteBackend.uiText("BTN_SECURITY_STOPSIGN_SAVE")
                                    // securityView is named so that the state of the button follows each answer of the server
                                    enabled: suiteBackend.securityView.safetySignAvailable === true && suiteBackend.stopSigningCanSave(stopSignBox.checked, stopKeyField.text)
                                    onClicked: {
                                        var key = stopKeyField.text
                                        stopKeyField.clear()
                                        suiteBackend.saveStopSigning(stopSignBox.checked, key)
                                    }
                                }
                                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_STOPSIGN_REMOVE");
                                    objectName: "securityStopKeyRemove"
                                    visible: suiteBackend.securityView.safetySignKeyStored === true
                                    text: suiteBackend.uiText("BTN_SECURITY_STOPSIGN_REMOVE")
                                    onClicked: {
                                        stopKeyField.clear()
                                        suiteBackend.removeStopKey()
                                    }
                                }
                            }
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.securityView.jdAvailable === true
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("TITLE_SECURITY_JD"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_JD_RELAY");
                            id: jdRelayBox
                            objectName: "securityJdRelayBox"
                            text: suiteBackend.uiText("LBL_SECURITY_JD_RELAY")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.jdRelayLocked
                            checked: suiteBackend.securityView.jdRelay === true
                        }
                        Text { text: suiteBackend.securityView.jdRelaySource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_JD_RELAY_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_JD_MAP"); color: window.textPrimary; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        TextArea { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_JD_MAP");
                            id: jdMapField
                            objectName: "securityJdMapField"
                            Layout.fillWidth: true
                            Layout.preferredHeight: 80
                            font.family: "monospace"
                            placeholderText: suiteBackend.uiText("LBL_SECURITY_JD_MAP_PLACEHOLDER")
                            text: suiteBackend.securityView.jdMapText
                        }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_JD_MAP_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.securityView.jdSilentAvailable === true; text: suiteBackend.uiText("LBL_SECURITY_JD_SILENT"); color: window.textPrimary; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_JD_SILENT");
                            id: jdSilentCombo
                            objectName: "securityJdSilentCombo"
                            visible: suiteBackend.securityView.jdSilentAvailable === true
                            Layout.preferredWidth: 420
                            enabled: !suiteBackend.securityView.jdSilentLocked
                            textRole: "label"
                            valueRole: "value"
                            model: [{ "label": suiteBackend.uiText("LBL_SECURITY_JD_SILENT_WITHHOLD"), "value": "withhold" }, { "label": suiteBackend.uiText("LBL_SECURITY_JD_SILENT_SERVER_STATE"), "value": "server-state" }]
                            currentIndex: suiteBackend.securityView.jdSilent === "server-state" ? 1 : 0
                        }
                        Text { visible: suiteBackend.securityView.jdSilentAvailable === true; text: suiteBackend.securityView.jdSilentSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { visible: suiteBackend.securityView.jdSilentAvailable === true; text: suiteBackend.uiText("LBL_SECURITY_JD_SILENT_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.securityView.jdExecAvailable === true; text: suiteBackend.uiText("LBL_SECURITY_JD_EXEC_TITLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_JD_EXEC");
                            id: jdExecEnabledBox
                            objectName: "securityJdExecEnabledBox"
                            visible: suiteBackend.securityView.jdExecAvailable === true
                            text: suiteBackend.uiText("LBL_SECURITY_JD_EXEC_ENABLED")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.jdExecEnabledLocked
                            checked: suiteBackend.securityView.jdExecEnabled === true
                        }
                        Text { visible: suiteBackend.securityView.jdExecAvailable === true; text: suiteBackend.securityView.jdExecEnabledSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { visible: suiteBackend.securityView.jdExecAvailable === true; text: suiteBackend.uiText("LBL_SECURITY_JD_EXEC_ENABLED_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_JD_LIVE");
                            id: jdExecLiveBox
                            objectName: "securityJdExecLiveBox"
                            visible: suiteBackend.securityView.jdExecAvailable === true
                            text: suiteBackend.uiText("LBL_SECURITY_JD_EXEC_LIVE")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.jdExecLiveLocked
                            checked: suiteBackend.securityView.jdExecLive === true
                        }
                        Text { visible: suiteBackend.securityView.jdExecAvailable === true; text: suiteBackend.securityView.jdExecLiveSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { visible: suiteBackend.securityView.jdExecAvailable === true; text: suiteBackend.uiText("LBL_SECURITY_JD_EXEC_LIVE_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_JD_REPLAN"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_JD_ALLOW");
                            id: jdAllowBox
                            objectName: "securityJdAllowBox"
                            text: suiteBackend.uiText("LBL_SECURITY_JD_ALLOW")
                            palette.windowText: window.textPrimary
                            enabled: suiteBackend.securityView.jdReplanEditable === true
                            checked: suiteBackend.securityView.jdAllow === true
                        }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_JD_TIMEOUT"); color: window.textPrimary; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_JD_TIMEOUT");
                            id: jdTimeoutField
                            objectName: "securityJdTimeoutField"
                            Layout.preferredWidth: 120
                            enabled: suiteBackend.securityView.jdReplanEditable === true
                            text: suiteBackend.securityView.jdTimeout
                        }
                        Text { text: suiteBackend.securityView.jdReplanNote; color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text {
                            objectName: "securityJdReloadChip"
                            visible: suiteBackend.securityView.jdReloadState !== undefined && suiteBackend.securityView.jdReloadState !== "none"
                            text: suiteBackend.securityView.jdReloadText || ""
                            font.bold: true
                            font.pixelSize: window.fs(10)
                            color: suiteBackend.securityView.jdReloadState === "applied" ? "#34d399" : (suiteBackend.securityView.jdReloadState === "failed" ? "#f87171" : (suiteBackend.securityView.jdReloadState === "pending" ? "#fbbf24" : "#94a3b8"))
                        }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_JD_SAVE");
                            objectName: "securityJdSave"
                            text: suiteBackend.uiText("COMMON_SAVE")
                            onClicked: {
                                var relay = jdRelayBox.checked, map = jdMapField.text, allow = jdAllowBox.checked, timeout = jdTimeoutField.text
                                var execEnabled = jdExecEnabledBox.checked, execLive = jdExecLiveBox.checked, silent = jdSilentCombo.currentValue
                                if (suiteBackend.jobDispatcherNeedsConfirmation(relay, map, allow, timeout, execEnabled, execLive, silent))
                                    window.requestConfirm(suiteBackend.uiText("TITLE_SECURITY_JD"), suiteBackend.uiText(suiteBackend.jobExecutorGoesLive(relay, map, allow, timeout, execEnabled, execLive, silent) ? "MSG_SECURITY_JD_EXEC_CONFIRM" : "MSG_SECURITY_JD_CONFIRM"), function() { suiteBackend.saveJobDispatcherOptions(relay, map, allow, timeout, execEnabled, execLive, silent) })
                                else
                                    suiteBackend.saveJobDispatcherOptions(relay, map, allow, timeout, execEnabled, execLive, silent)
                            }
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.securityView.rlAvailable === true
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_SECURITY_RL"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_RL_ENABLED");
                            id: rlEnabledBox
                            objectName: "securityRlEnabledBox"
                            text: suiteBackend.uiText("LBL_SECURITY_RL_ENABLED")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.rlEnabledLocked
                            checked: suiteBackend.securityView.rlEnabled === true
                        }
                        Text { text: suiteBackend.securityView.rlEnabledSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Repeater {
                            id: rlRepeater
                            objectName: "securityRlRepeater"
                            model: suiteBackend.securityView.rlRows
                            delegate: ColumnLayout {
                                property string limitKey: modelData.key
                                property string typed: rlField.text
                                Layout.fillWidth: true
                                spacing: 2
                                Text { text: modelData.label; color: window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_RL_VALUE");
                                    id: rlField
                                    objectName: "securityRlField_" + modelData.key
                                    text: modelData.value
                                    enabled: !modelData.locked
                                    inputMethodHints: Qt.ImhDigitsOnly
                                    Layout.preferredWidth: 140
                                }
                                Text { text: modelData.note; color: "#556070"; font.pixelSize: window.fs(9) }
                            }
                        }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_RL_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_RL_SAVE");
                            objectName: "securityRlSave"
                            text: suiteBackend.uiText("BTN_SECURITY_RL_SAVE")
                            onClicked: {
                                var values = {}
                                for (var i = 0; i < rlRepeater.count; i++) {
                                    var row = rlRepeater.itemAt(i)
                                    if (row) values[row.limitKey] = row.typed
                                }
                                var json = JSON.stringify(values)
                                var enabled = rlEnabledBox.checked
                                if (suiteBackend.rateLimitsValid(json) && suiteBackend.rateLimitsNeedsConfirmation(enabled))
                                    window.requestConfirm(suiteBackend.uiText("TITLE_SECURITY_RL"), suiteBackend.uiText("MSG_SECURITY_RL_CONFIRM"), function() { suiteBackend.saveRateLimitsOptions(enabled, json) })
                                else
                                    suiteBackend.saveRateLimitsOptions(enabled, json)
                            }
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.securityView.bridgesAvailable === true
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_SECURITY_BRIDGES"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_BRIDGES_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { objectName: "securityBridgesDelivery"; text: suiteBackend.securityView.bridgesDelivery; color: "#8a96a6"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { objectName: "securityBridgesSigning"; visible: text !== ""; text: suiteBackend.securityView.bridgesSigning; color: "#8a96a6"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Repeater {
                            id: bridgesRepeater
                            objectName: "securityBridgesRepeater"
                            model: suiteBackend.securityView.bridgesOptions
                            delegate: ColumnLayout {
                                property string optionId: modelData.id
                                property var currentValue: modelData.isChoice ? bridgeChoice.currentValue : bridgeSwitch.checked
                                Layout.fillWidth: true
                                spacing: 2
                                Text { text: modelData.bridge; color: "#556070"; font.pixelSize: window.fs(9); font.bold: true }
                                CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_BRIDGE_CHECK");
                                    id: bridgeSwitch
                                    objectName: "securityBridgeSwitch_" + modelData.id
                                    visible: !modelData.isChoice
                                    text: modelData.label
                                    palette.windowText: window.textPrimary
                                    checked: modelData.value === true
                                }
                                RowLayout {
                                    visible: modelData.isChoice
                                    spacing: 8
                                    Text { text: modelData.label; color: window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                    ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_BRIDGE_SELECT");
                                        id: bridgeChoice
                                        objectName: "securityBridgeChoice_" + modelData.id
                                        model: modelData.choices
                                        textRole: "label"
                                        valueRole: "value"
                                        currentIndex: Math.max(0, indexOfValue(modelData.value))
                                    }
                                }
                                Text { text: modelData.note; color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            }
                        }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_BRIDGES_SAVE");
                            objectName: "securityBridgesSave"
                            text: suiteBackend.uiText("COMMON_SAVE")
                            onClicked: {
                                var values = {}
                                for (var i = 0; i < bridgesRepeater.count; i++) {
                                    var row = bridgesRepeater.itemAt(i)
                                    if (row) values[row.optionId] = row.currentValue
                                }
                                var json = JSON.stringify(values)
                                if (suiteBackend.bridgesNeedsConfirmation(json))
                                    window.requestConfirm(suiteBackend.uiText("TITLE_SECURITY_BRIDGES"), suiteBackend.uiText("MSG_SECURITY_BRIDGES_CONFIRM"), function() { suiteBackend.saveBridgesOptions(json) })
                                else
                                    suiteBackend.saveBridgesOptions(json)
                            }
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.securityView.trustedNetworksAvailable === true
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_SECURITY_TRUSTED"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_TRUSTED");
                            id: trustedNetworksBox
                            objectName: "securityTrustedNetworksBox"
                            text: suiteBackend.uiText("LBL_SECURITY_TRUSTED_ENABLED")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.trustedNetworksEnabledLocked
                            checked: suiteBackend.securityView.trustedNetworksEnabled === true
                        }
                        Text { text: suiteBackend.securityView.trustedNetworksEnabledSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_TRUSTED_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_TRUSTED_SAVE");
                            objectName: "securityTrustedNetworksSave"
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: !suiteBackend.securityView.trustedNetworksEnabledLocked
                            onClicked: {
                                var wantedTrusted = trustedNetworksBox.checked
                                if (suiteBackend.trustedNetworksNeedsConfirmation(wantedTrusted))
                                    window.requestConfirm(suiteBackend.uiText("TITLE_SECURITY_TRUSTED_OFF"), suiteBackend.uiText("MSG_SECURITY_TRUSTED_OFF_CONFIRM"), function() { suiteBackend.saveTrustedNetworksOptions(wantedTrusted) })
                                else
                                    suiteBackend.saveTrustedNetworksOptions(wantedTrusted)
                            }
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.hubGateView.visible === true
                        objectName: "hubGatePanel"
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("HUBGATE_TITLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        Text { text: suiteBackend.uiText("HUBGATE_DESC"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.hubGateView.error !== ""; text: suiteBackend.hubGateView.error; color: "#ee6b80"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CHG_SWITCH");
                            id: hubGateBox
                            objectName: "hubGateBox"
                            visible: suiteBackend.hubGateView.available === true
                            text: suiteBackend.uiText("HUBGATE_LABEL")
                            palette.windowText: window.textPrimary
                            checked: suiteBackend.hubGateView.allow === true
                        }
                        Text { visible: suiteBackend.hubGateView.available === true; objectName: "hubGateState"; text: suiteBackend.hubGateView.state; color: suiteBackend.hubGateView.allow === true ? "#e0a030" : "#4cc38a"; font.pixelSize: window.fs(10); font.bold: true }
                        Text { visible: suiteBackend.hubGateView.available === true; text: suiteBackend.hubGateView.kept; color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text {
                            visible: suiteBackend.hubGateView.available === true && ((hubGateBox.checked && suiteBackend.hubGateView.canTurnOn !== true) || (!hubGateBox.checked && suiteBackend.hubGateView.canTurnOff !== true))
                            text: hubGateBox.checked ? suiteBackend.hubGateView.blockedOn : suiteBackend.hubGateView.blockedOff
                            color: "#e0a030"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true
                        }
                        Text { visible: suiteBackend.hubGateView.message !== ""; text: suiteBackend.hubGateView.message; color: "#4cc38a"; font.pixelSize: window.fs(10) }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SW_SAVE");
                            objectName: "hubGateSave"
                            visible: suiteBackend.hubGateView.available === true
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: hubGateBox.checked !== (suiteBackend.hubGateView.allow === true) && (hubGateBox.checked ? suiteBackend.hubGateView.canTurnOn === true : suiteBackend.hubGateView.canTurnOff === true)
                            onClicked: {
                                var wanted = hubGateBox.checked
                                if (suiteBackend.hubGateNeedsConfirmation(wanted))
                                    window.requestConfirm(suiteBackend.uiText("HUBGATE_CONFIRM_TITLE"), suiteBackend.uiText("HUBGATE_CONFIRM_MESSAGE"), function() { suiteBackend.saveHubGate(wanted) })
                                else
                                    suiteBackend.saveHubGate(wanted)
                            }
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.plannerIdentityView.visible === true
                        objectName: "plannerIdentityPanel"
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("PLANNERID_TITLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        Text { text: suiteBackend.uiText("PLANNERID_DESC"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.plannerIdentityView.error !== ""; text: suiteBackend.plannerIdentityView.error; color: "#ee6b80"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PLI_SWITCH");
                            id: plannerIdentityBox
                            objectName: "plannerIdentityBox"
                            visible: suiteBackend.plannerIdentityView.available === true
                            text: suiteBackend.uiText("PLANNERID_LABEL")
                            palette.windowText: window.textPrimary
                            checked: suiteBackend.plannerIdentityView.require === true
                        }
                        Text { visible: suiteBackend.plannerIdentityView.available === true; objectName: "plannerIdentityState"; text: suiteBackend.plannerIdentityView.state; color: suiteBackend.plannerIdentityView.require === true ? "#4cc38a" : "#e0a030"; font.pixelSize: window.fs(10); font.bold: true }
                        Text { visible: suiteBackend.plannerIdentityView.available === true; text: suiteBackend.plannerIdentityView.kept; color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text {
                            visible: suiteBackend.plannerIdentityView.available === true && plannerIdentityBox.checked !== (suiteBackend.plannerIdentityView.require === true) && suiteBackend.plannerIdentityView.canChange !== true
                            text: suiteBackend.plannerIdentityView.blocked
                            color: "#e0a030"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true
                        }
                        Text { visible: suiteBackend.plannerIdentityView.message !== ""; text: suiteBackend.plannerIdentityView.message; color: "#4cc38a"; font.pixelSize: window.fs(10) }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SW_SAVE");
                            objectName: "plannerIdentitySave"
                            visible: suiteBackend.plannerIdentityView.available === true
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: plannerIdentityBox.checked !== (suiteBackend.plannerIdentityView.require === true) && suiteBackend.plannerIdentityView.canChange === true
                            onClicked: {
                                var wanted = plannerIdentityBox.checked
                                if (suiteBackend.plannerIdentityNeedsConfirmation(wanted))
                                    window.requestConfirm(suiteBackend.uiText("PLANNERID_CONFIRM_TITLE"), suiteBackend.uiText("PLANNERID_CONFIRM_MESSAGE"), function() { suiteBackend.savePlannerIdentity(wanted) })
                                else
                                    suiteBackend.savePlannerIdentity(wanted)
                            }
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.watchNoticeView.visible === true
                        objectName: "watchNoticePanel"
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("WATCHNOTICE_TITLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        Text { text: suiteBackend.uiText("WATCHNOTICE_DESC"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { text: suiteBackend.watchNoticeView.lines || ""; textFormat: Text.PlainText; color: window.textPrimary; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    }
                    ColumnLayout {
                        visible: suiteBackend.serviceIdentityView.visible === true
                        objectName: "serviceIdentityPanel"
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("SERVICEID_TITLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        Text { text: suiteBackend.uiText("SERVICEID_DESC"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.serviceIdentityView.error !== ""; text: suiteBackend.serviceIdentityView.error; color: "#ee6b80"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SID_SWITCH");
                            id: serviceIdentityBox
                            objectName: "serviceIdentityBox"
                            visible: suiteBackend.serviceIdentityView.available === true
                            enabled: suiteBackend.serviceIdentityView.locked !== true
                            text: suiteBackend.uiText("SERVICEID_LABEL")
                            palette.windowText: window.textPrimary
                            checked: suiteBackend.serviceIdentityView.enabled === true
                        }
                        Text { visible: suiteBackend.serviceIdentityView.available === true; objectName: "serviceIdentityState"; text: suiteBackend.serviceIdentityView.state; color: suiteBackend.serviceIdentityView.enabled === true ? "#4cc38a" : "#8a97a8"; font.pixelSize: window.fs(10); font.bold: true; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.serviceIdentityView.available === true && suiteBackend.serviceIdentityView.locked === true; text: suiteBackend.serviceIdentityView.lockedText; color: "#e0a030"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.serviceIdentityView.available === true && !serviceIdentityBox.checked && suiteBackend.serviceIdentityView.enabled === true; text: suiteBackend.serviceIdentityView.offWarning; color: "#e0a030"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.serviceIdentityView.message !== ""; text: suiteBackend.serviceIdentityView.message; color: "#4cc38a"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SW_SAVE");
                            objectName: "serviceIdentitySave"
                            visible: suiteBackend.serviceIdentityView.available === true
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: serviceIdentityBox.checked !== (suiteBackend.serviceIdentityView.enabled === true) && suiteBackend.serviceIdentityView.locked !== true
                            onClicked: {
                                var wanted = serviceIdentityBox.checked
                                if (suiteBackend.serviceIdentityNeedsConfirmation(wanted))
                                    window.requestConfirm(suiteBackend.uiText("SERVICEID_CONFIRM_TITLE"), suiteBackend.uiText("SERVICEID_CONFIRM_MESSAGE"), function() { suiteBackend.saveServiceIdentity(wanted) })
                                else
                                    suiteBackend.saveServiceIdentity(wanted)
                            }
                        }
                        Text { visible: suiteBackend.serviceIdentityView.available === true; text: suiteBackend.serviceIdentityView.servicesTitle; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(10) }
                        Text { visible: suiteBackend.serviceIdentityView.available === true; objectName: "serviceIdentityAccepts"; text: suiteBackend.serviceIdentityView.accepts; color: "#8a97a8"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.serviceIdentityView.available === true; text: suiteBackend.serviceIdentityView.ownVerifier; color: "#8a97a8"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.serviceIdentityView.available === true; text: suiteBackend.serviceIdentityView.notYet; color: "#8a97a8"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.serviceIdentityView.available === true; text: suiteBackend.serviceIdentityView.orderTitle; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(10) }
                        Text { visible: suiteBackend.serviceIdentityView.available === true; text: suiteBackend.serviceIdentityView.order1; color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.serviceIdentityView.available === true; text: suiteBackend.serviceIdentityView.order2; color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.serviceIdentityView.available === true; text: suiteBackend.serviceIdentityView.order3; color: "#e0a030"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    }
                    ColumnLayout {
                        visible: suiteBackend.detectionHefView.visible === true
                        objectName: "detectionHefPanel"
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("DETHEF_TITLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        Text { text: suiteBackend.uiText("DETHEF_DESC"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.detectionHefView.error !== ""; text: suiteBackend.detectionHefView.error; color: "#ee6b80"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_HEF_SWITCH");
                            id: detectionHefBox
                            objectName: "detectionHefBox"
                            enabled: suiteBackend.detectionHefView.locked !== true
                            text: suiteBackend.uiText("DETHEF_LABEL")
                            palette.windowText: window.textPrimary
                            checked: suiteBackend.detectionHefView.enabled === true
                        }
                        Text { text: suiteBackend.uiText("DETHEF_HINT"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.detectionHefView.locked === true; text: suiteBackend.detectionHefView.lockedText; color: "#e0a030"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.detectionHefView.message !== ""; text: suiteBackend.detectionHefView.message; color: "#4cc38a"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SW_SAVE");
                            objectName: "detectionHefSave"
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: detectionHefBox.checked !== (suiteBackend.detectionHefView.enabled === true) && suiteBackend.detectionHefView.locked !== true
                            onClicked: {
                                var wanted = detectionHefBox.checked
                                if (suiteBackend.detectionHefNeedsConfirmation(wanted))
                                    window.requestConfirm(suiteBackend.uiText("DETHEF_CONFIRM_TITLE"), suiteBackend.uiText("DETHEF_CONFIRM_MESSAGE"), function() { suiteBackend.saveDetectionHef(wanted) })
                                else
                                    suiteBackend.saveDetectionHef(wanted)
                            }
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.liveActivityView.visible === true
                        objectName: "liveActivityPanel"
                        Layout.fillWidth: true
                        spacing: 6
                        property string wantedLevel: suiteBackend.liveActivityView.level
                        Text { text: suiteBackend.uiText("LIVEACT_TITLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        Text { text: suiteBackend.uiText("LIVEACT_DESC"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.liveActivityView.error !== ""; text: suiteBackend.liveActivityView.error; color: "#ee6b80"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_LA_ON");
                            id: liveActivityBox
                            objectName: "liveActivityBox"
                            enabled: suiteBackend.liveActivityView.locked !== true
                            text: suiteBackend.uiText("LIVEACT_LABEL")
                            palette.windowText: window.textPrimary
                            checked: suiteBackend.liveActivityView.enabled === true
                        }
                        Text { visible: suiteBackend.liveActivityView.pushOffText !== ""; text: suiteBackend.liveActivityView.pushOffText; color: "#e0a030"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { text: suiteBackend.uiText("LIVEACT_LEVEL_TITLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(10) }
                        Repeater {
                            model: suiteBackend.liveActivityView.levels
                            delegate: RadioButton { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_LA_LEVEL");
                                required property var modelData
                                objectName: "liveActivityLevel_" + modelData.id
                                enabled: suiteBackend.liveActivityView.locked !== true
                                text: modelData.label
                                palette.windowText: window.textPrimary
                                checked: modelData.id === parent.wantedLevel
                                onClicked: parent.wantedLevel = modelData.id
                            }
                        }
                        Text { text: suiteBackend.uiText("LIVEACT_LOCK_SCREEN_NOTE"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.liveActivityView.locked === true; text: suiteBackend.liveActivityView.lockedText; color: "#e0a030"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.liveActivityView.message !== ""; text: suiteBackend.liveActivityView.message; color: "#4cc38a"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SW_SAVE");
                            objectName: "liveActivitySave"
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: suiteBackend.liveActivityView.locked !== true && (liveActivityBox.checked !== (suiteBackend.liveActivityView.enabled === true) || parent.wantedLevel !== suiteBackend.liveActivityView.level)
                            onClicked: {
                                var on = liveActivityBox.checked
                                var level = parent.wantedLevel
                                if (suiteBackend.liveActivityNeedsConfirmation(on, level))
                                    window.requestConfirm(suiteBackend.uiText("LIVEACT_CONFIRM_TITLE"), suiteBackend.uiText("LIVEACT_CONFIRM_MESSAGE_" + level.toUpperCase()), function() { suiteBackend.saveLiveActivity(on, level) })
                                else
                                    suiteBackend.saveLiveActivity(on, level)
                            }
                        }
                    }
                    ColumnLayout {
                        objectName: "twinFeedPanel"
                        Layout.fillWidth: true
                        spacing: 4
                        Text { text: suiteBackend.uiText("TWINLIVE_TITLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        Text { text: suiteBackend.uiText("TWINLIVE_DESC"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TW_WATCH");
                            objectName: "twinFeedBox"
                            text: suiteBackend.uiText("TWINLIVE_LABEL")
                            palette.windowText: window.textPrimary
                            checked: suiteBackend.twinFeedView.watching === true
                            onClicked: suiteBackend.setTwinFeedWatching(checked)
                        }
                        Text { objectName: "twinFeedLink"; text: suiteBackend.twinFeedView.link; color: "#8a97a8"; font.bold: true; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.twinFeedView.state !== ""; objectName: "twinFeedState"; text: suiteBackend.twinFeedView.state; color: "#c8d0da"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.twinFeedView.status !== ""; objectName: "twinFeedStatus"; text: suiteBackend.twinFeedView.status; color: "#e0a030"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.twinFeedView.vehicles !== ""; objectName: "twinFeedVehicles"; text: suiteBackend.twinFeedView.vehicles; color: "#c8d0da"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    }
                    ColumnLayout {
                        objectName: "toolArmsPanel"
                        Layout.fillWidth: true
                        spacing: 4
                        RowLayout {
                            Layout.fillWidth: true
                            Text { text: suiteBackend.uiText("TOOLARMS_TITLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_GEN_REFRESH"); objectName: "toolArmsRefresh"; text: suiteBackend.uiText("TOOLARMS_REFRESH"); onClicked: suiteBackend.refreshToolArms() }
                        }
                        Text { text: suiteBackend.uiText("TOOLARMS_DESC"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.toolArmsView.error !== ""; objectName: "toolArmsProblem"; text: suiteBackend.toolArmsView.error; color: "#e0a030"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.toolArmsView.available === true; objectName: "toolArmsSummary"; text: suiteBackend.toolArmsView.summary; color: "#8a97a8"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.toolArmsView.empty !== ""; objectName: "toolArmsEmpty"; text: suiteBackend.toolArmsView.empty; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Repeater {
                            model: suiteBackend.toolArmsView.rows
                            Text {
                                required property var modelData
                                text: modelData.text
                                color: modelData.level === "armed" ? "#ee6b80" : modelData.level === "warning" ? "#e0a030" : modelData.level === "unknown" ? "#8a97a8" : "#4cc38a"
                                font.pixelSize: window.fs(10)
                                font.family: "monospace"
                                wrapMode: Text.WordWrap
                                Layout.fillWidth: true
                            }
                        }
                        Text { visible: suiteBackend.toolArmsView.available === true; text: suiteBackend.toolArmsView.staleNote; color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    }
                    ColumnLayout {
                        visible: suiteBackend.hilBridgeView.visible === true
                        objectName: "hilBridgePanel"
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("HILBRIDGE_TITLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        Text { text: suiteBackend.uiText("HILBRIDGE_DESC"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.hilBridgeView.error !== ""; text: suiteBackend.hilBridgeView.error; color: "#ee6b80"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_HIL_SWITCH");
                            id: hilBridgeBox
                            objectName: "hilBridgeBox"
                            visible: suiteBackend.hilBridgeView.available === true
                            text: suiteBackend.uiText("HILBRIDGE_LABEL")
                            palette.windowText: window.textPrimary
                            checked: suiteBackend.hilBridgeView.require === true
                        }
                        Text { visible: suiteBackend.hilBridgeView.available === true; objectName: "hilBridgeState"; text: suiteBackend.hilBridgeView.state; color: suiteBackend.hilBridgeView.require === true ? "#4cc38a" : "#8a95a5"; font.pixelSize: window.fs(10); font.bold: true }
                        Text { visible: suiteBackend.hilBridgeView.available === true; text: suiteBackend.hilBridgeView.kept; color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.hilBridgeView.locked !== ""; text: suiteBackend.hilBridgeView.locked; color: "#e0a030"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text {
                            id: hilBridgeBlocked
                            property string reason: suiteBackend.hilBridgeView.available === true ? suiteBackend.hilBridgeBlockedText(hilBridgeBox.checked) : ""
                            visible: reason !== ""
                            text: reason
                            color: "#e0a030"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true
                        }
                        Text { visible: suiteBackend.hilBridgeView.message !== ""; text: suiteBackend.hilBridgeView.message; color: "#4cc38a"; font.pixelSize: window.fs(10) }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SW_SAVE");
                            objectName: "hilBridgeSave"
                            visible: suiteBackend.hilBridgeView.available === true
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: hilBridgeBox.checked !== (suiteBackend.hilBridgeView.require === true) && hilBridgeBlocked.reason === ""
                            onClicked: {
                                var wanted = hilBridgeBox.checked
                                window.requestConfirm(
                                    suiteBackend.uiText(wanted ? "HILBRIDGE_CONFIRM_ON_TITLE" : "HILBRIDGE_CONFIRM_OFF_TITLE"),
                                    suiteBackend.uiText(wanted ? "HILBRIDGE_CONFIRM_ON_MESSAGE" : "HILBRIDGE_CONFIRM_OFF_MESSAGE"),
                                    function() { suiteBackend.saveHilBridge(wanted) })
                            }
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.droidEstopView.visible === true
                        objectName: "droidEstopPanel"
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("DROIDESTOP_TITLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        Text { text: suiteBackend.uiText("DROIDESTOP_DESC"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.droidEstopView.error !== ""; text: suiteBackend.droidEstopView.error; color: "#ee6b80"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_DR_SWITCH");
                            id: droidEstopBox
                            objectName: "droidEstopBox"
                            visible: suiteBackend.droidEstopView.available === true
                            text: suiteBackend.uiText("DROIDESTOP_LABEL")
                            palette.windowText: window.textPrimary
                            checked: suiteBackend.droidEstopView.enabled === true
                        }
                        Text { visible: suiteBackend.droidEstopView.available === true; objectName: "droidEstopState"; text: suiteBackend.droidEstopView.state; color: suiteBackend.droidEstopView.enabled === true ? "#4cc38a" : "#8a96a8"; font.pixelSize: window.fs(10); font.bold: true; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.droidEstopView.link !== ""; text: suiteBackend.droidEstopView.link; color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.droidEstopView.message !== ""; text: suiteBackend.droidEstopView.message; color: "#4cc38a"; font.pixelSize: window.fs(10) }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SW_SAVE");
                            objectName: "droidEstopSave"
                            visible: suiteBackend.droidEstopView.available === true
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: droidEstopBox.checked !== (suiteBackend.droidEstopView.enabled === true)
                            onClicked: {
                                var wanted = droidEstopBox.checked
                                window.requestConfirm(
                                    suiteBackend.uiText(wanted ? "DROIDESTOP_CONFIRM_ON_TITLE" : "DROIDESTOP_CONFIRM_OFF_TITLE"),
                                    suiteBackend.uiText(wanted ? "DROIDESTOP_CONFIRM_ON_MESSAGE" : "DROIDESTOP_CONFIRM_OFF_MESSAGE"),
                                    function() { suiteBackend.saveDroidEstop(wanted) })
                            }
                        }
                    }
                    ColumnLayout {
                        objectName: "ros2SecurityPanel"
                        Layout.fillWidth: true
                        spacing: 6
                        property var live: suiteBackend.ros2SecurityLive
                        property var sros2: suiteBackend.ros2SecurityView(ros2SecurityBox.checked)
                        Text { text: suiteBackend.uiText("ROS2SEC_TITLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        Text { text: suiteBackend.uiText("ROS2SEC_DESC"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: parent.live.problem !== ""; objectName: "ros2SecurityProblem"; text: parent.live.problem; color: "#ee6b80"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: parent.live.live !== true; objectName: "ros2SecurityNotReported"; text: parent.sros2.notReported; color: "#e0a030"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_ROS_REQUIRE");
                            id: ros2SecurityBox
                            objectName: "ros2SecurityBox"
                            text: suiteBackend.uiText(parent.live.live === true ? "ROS2SEC_LABEL_LIVE" : "ROS2SEC_LABEL")
                            palette.windowText: window.textPrimary
                            checked: parent.live.live === true && parent.live.require === true
                        }
                        Text { visible: parent.live.live !== true; objectName: "ros2SecurityState"; text: parent.sros2.state; color: parent.sros2.prepared ? "#6cb4ee" : "#8a95a5"; font.pixelSize: window.fs(10); font.bold: true; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: parent.live.live !== true && parent.sros2.prepared; text: suiteBackend.uiText("ROS2SEC_CONFIG_TITLE"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: parent.live.live !== true && parent.sros2.prepared; objectName: "ros2SecurityConfig"; text: parent.sros2.config; color: window.textPrimary; font.family: "monospace"; font.pixelSize: window.fs(10); wrapMode: Text.WrapAnywhere; Layout.fillWidth: true }
                        Text { visible: parent.live.live !== true && parent.sros2.prepared; text: suiteBackend.uiText("ROS2SEC_ENV_TITLE"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: parent.live.live !== true && parent.sros2.prepared; objectName: "ros2SecurityEnvironment"; text: parent.sros2.environment; color: window.textPrimary; font.family: "monospace"; font.pixelSize: window.fs(10); wrapMode: Text.WrapAnywhere; Layout.fillWidth: true }
                        Text { visible: parent.live.live === true; objectName: "ros2SecurityFileState"; text: parent.live.state; color: parent.live.require === true ? "#4cc38a" : "#8a95a5"; font.pixelSize: window.fs(10); font.bold: true; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: parent.live.live === true; objectName: "ros2SecurityActive"; text: parent.live.active; color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: parent.live.restart !== ""; objectName: "ros2SecurityRestart"; text: parent.live.restart; color: "#e0a030"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: parent.live.live === true; objectName: "ros2SecurityEnvironmentState"; text: parent.live.environment; color: parent.live.environmentReady === true ? "#556070" : "#e0a030"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text {
                            id: ros2SecurityBlocked
                            property string reason: parent.live.live === true ? suiteBackend.ros2SecurityBlockedText(ros2SecurityBox.checked) : ""
                            visible: reason !== ""
                            objectName: "ros2SecurityBlocked"
                            text: reason
                            color: "#e0a030"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true
                        }
                        Text { visible: parent.live.message !== ""; objectName: "ros2SecuritySaved"; text: parent.live.message; color: "#4cc38a"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SW_SAVE");
                            objectName: "ros2SecuritySave"
                            visible: parent.live.live === true
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: ros2SecurityBox.checked !== (parent.live.require === true) && ros2SecurityBlocked.reason === ""
                            onClicked: {
                                var wanted = ros2SecurityBox.checked
                                window.requestConfirm(
                                    suiteBackend.uiText(wanted ? "ROS2SEC_CONFIRM_ON_TITLE" : "ROS2SEC_CONFIRM_OFF_TITLE"),
                                    suiteBackend.uiText(wanted ? "ROS2SEC_CONFIRM_ON_MESSAGE" : "ROS2SEC_CONFIRM_OFF_MESSAGE"),
                                    function() { suiteBackend.saveRos2Security(wanted) })
                            }
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.opsProposalsView.visible === true
                        objectName: "opsProposalsPanel"
                        Layout.fillWidth: true
                        spacing: 6
                        RowLayout {
                            Layout.fillWidth: true
                            Text { text: suiteBackend.uiText("OPSPROP_TITLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11); Layout.fillWidth: true; wrapMode: Text.WordWrap }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_GEN_REFRESH"); objectName: "opsProposalsRefresh"; text: suiteBackend.uiText("OPSPROP_REFRESH"); onClicked: suiteBackend.refreshOpsProposals() }
                        }
                        Text { text: suiteBackend.uiText("OPSPROP_DESC"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.opsProposalsView.error !== ""; text: suiteBackend.opsProposalsView.error; color: "#ee6b80"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.opsProposalsView.message !== ""; text: suiteBackend.opsProposalsView.message; color: "#4cc38a"; font.pixelSize: window.fs(10) }
                        Text { visible: suiteBackend.opsProposalsView.available === true && suiteBackend.opsProposalsView.none === true; objectName: "opsProposalsNone"; text: suiteBackend.uiText("OPSPROP_NONE"); color: "#556070"; font.pixelSize: window.fs(10) }
                        Repeater {
                            model: suiteBackend.opsProposalsView.pending
                            delegate: ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 3
                                property string incidentId: modelData.incidentId
                                Text { text: modelData.title; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                Text { text: modelData.symptom; color: "#8a95a5"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                Text { text: modelData.meta; color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                RowLayout {
                                    spacing: 8
                                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_OPS_YES");
                                        objectName: "opsProposalApprove"
                                        text: suiteBackend.uiText("COMMON_APPROVE")
                                        onClicked: {
                                            var id = incidentId
                                            window.requestConfirm(suiteBackend.uiText("OPSPROP_CONFIRM_TITLE"), suiteBackend.opsProposalConfirmMessage(id), function() { suiteBackend.decideOpsProposal(id, "approved") })
                                        }
                                    }
                                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_OPS_NO"); objectName: "opsProposalReject"; text: suiteBackend.uiText("OPSPROP_REJECT"); onClicked: suiteBackend.decideOpsProposal(incidentId, "rejected") }
                                }
                            }
                        }
                        Repeater {
                            model: suiteBackend.opsProposalsView.decided
                            delegate: Text { text: modelData; color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.securityView.nodeHealthAvailable === true
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_SECURITY_NODEHEALTH"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_NODEHEALTH");
                            id: nodeHealthBox
                            objectName: "securityNodeHealthBox"
                            text: suiteBackend.uiText("LBL_SECURITY_NODEHEALTH_ENABLED")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.nodeHealthEnabledLocked
                            checked: suiteBackend.securityView.nodeHealthEnabled === true
                        }
                        Text { text: suiteBackend.securityView.nodeHealthEnabledSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_NODEHEALTH_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_NODEHEALTH_SAVE");
                            objectName: "securityNodeHealthSave"
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: !suiteBackend.securityView.nodeHealthEnabledLocked
                            onClicked: suiteBackend.saveNodeHealthOptions(nodeHealthBox.checked)
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.securityView.ecosystemHealthAvailable === true
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_SECURITY_ECOHEALTH"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_ECOHEALTH");
                            id: ecosystemHealthBox
                            objectName: "securityEcosystemHealthBox"
                            text: suiteBackend.uiText("LBL_SECURITY_ECOHEALTH_ENABLED")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.ecosystemHealthEnabledLocked
                            checked: suiteBackend.securityView.ecosystemHealthEnabled === true
                        }
                        Text { text: suiteBackend.securityView.ecosystemHealthEnabledSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_ECOHEALTH_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_ECOHEALTH_SAVE");
                            objectName: "securityEcosystemHealthSave"
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: !suiteBackend.securityView.ecosystemHealthEnabledLocked
                            onClicked: suiteBackend.saveEcosystemHealthOptions(ecosystemHealthBox.checked)
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.securityView.twinRelayAvailable === true
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_SECURITY_TWINRELAY"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_TWIN");
                            id: twinRelayBox
                            objectName: "securityTwinRelayBox"
                            text: suiteBackend.uiText("LBL_SECURITY_TWINRELAY_ENABLED")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.twinRelayEnabledLocked
                            checked: suiteBackend.securityView.twinRelayEnabled === true
                        }
                        Text { text: suiteBackend.securityView.twinRelayEnabledSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_TWINRELAY_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_TWIN_SAVE");
                            objectName: "securityTwinRelaySave"
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: !suiteBackend.securityView.twinRelayEnabledLocked
                            onClicked: suiteBackend.saveTwinRelayOptions(twinRelayBox.checked)
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.securityView.orchAvailable === true
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_SECURITY_ORCH"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_ORC_RETRY");
                            id: orchBox
                            objectName: "securityOrchBox"
                            text: suiteBackend.uiText("LBL_SECURITY_ORCH_RETRY")
                            palette.windowText: window.textPrimary
                            enabled: suiteBackend.securityView.orchEditable === true
                            checked: suiteBackend.securityView.orchRetry === true
                        }
                        Text { text: suiteBackend.securityView.orchNote; color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SW_SAVE");
                            objectName: "securityOrchSave"
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: suiteBackend.securityView.orchEditable === true
                            onClicked: {
                                var retry = orchBox.checked
                                if (suiteBackend.orchestratorNeedsConfirmation(retry))
                                    window.requestConfirm(suiteBackend.uiText("LBL_SECURITY_ORCH"), suiteBackend.uiText("MSG_SECURITY_ORCH_CONFIRM"), function() { suiteBackend.saveOrchestratorOptions(retry) })
                                else
                                    suiteBackend.saveOrchestratorOptions(retry)
                            }
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.securityView.rulAvailable === true
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_SECURITY_RUL"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_RUL");
                            id: rulBox
                            objectName: "securityRulBox"
                            text: suiteBackend.uiText("LBL_SECURITY_RUL_ENABLED")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.rulEnabledLocked
                            checked: suiteBackend.securityView.rulEnabled === true
                        }
                        Text { text: suiteBackend.securityView.rulEnabledSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_RUL_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_RUL_SAVE");
                            objectName: "securityRulSave"
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: !suiteBackend.securityView.rulEnabledLocked
                            onClicked: suiteBackend.saveRulOptions(rulBox.checked)
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.securityView.productionAvailable === true
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_SECURITY_PRODUCTION"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_PROD_RDP");
                            id: productionRdpBox
                            objectName: "securityProductionRdpBox"
                            text: suiteBackend.uiText("LBL_SECURITY_PRODUCTION_RDP")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.productionRdpLocked
                            checked: suiteBackend.securityView.productionRdp === true
                        }
                        Text { text: suiteBackend.securityView.productionRdpSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_PRODUCTION_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_PROD_SAVE");
                            objectName: "securityProductionSave"
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: !suiteBackend.securityView.productionRdpLocked
                            onClicked: {
                                var on = productionRdpBox.checked
                                if (suiteBackend.productionNeedsConfirmation(on))
                                    window.requestConfirm(suiteBackend.uiText("TITLE_SECURITY_PRODUCTION"), suiteBackend.uiText("MSG_SECURITY_PRODUCTION_CONFIRM"), function() { suiteBackend.saveProductionOptions(on) })
                                else
                                    suiteBackend.saveProductionOptions(on)
                            }
                        }
                        ColumnLayout {
                            visible: suiteBackend.securityView.productionAsymAvailable === true
                            Layout.fillWidth: true
                            spacing: 6
                            CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_ASYM_REQUIRED");
                                id: productionAsymBox
                                objectName: "securityProductionAsymBox"
                                text: suiteBackend.uiText("LBL_SECURITY_ASYMMETRIC")
                                palette.windowText: window.textPrimary
                                enabled: !suiteBackend.securityView.productionAsymLocked
                                checked: suiteBackend.securityView.productionAsym === true
                            }
                            Text { text: suiteBackend.securityView.productionAsymSource; color: "#556070"; font.pixelSize: window.fs(9) }
                            Text { text: suiteBackend.uiText("LBL_SECURITY_ASYMMETRIC_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_ASYM_SAVE");
                                objectName: "securityProductionAsymSave"
                                text: suiteBackend.uiText("COMMON_SAVE")
                                enabled: !suiteBackend.securityView.productionAsymLocked
                                onClicked: suiteBackend.saveAsymmetricSignature(productionAsymBox.checked)
                            }
                        }
                    }
                    ColumnLayout {
                        id: ingestSection
                        objectName: "securityIngestSection"
                        visible: suiteBackend.securityView.ingestAvailable === true
                        Layout.fillWidth: true
                        spacing: 6
                        property var ingestWanted: ({})
                        Text { text: suiteBackend.uiText("LBL_SECURITY_INGEST"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_INGEST_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Repeater {
                            model: suiteBackend.securityView.ingestRows
                            delegate: ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 2
                                CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_ING_SWITCH");
                                    objectName: "securityIngest_" + modelData.key
                                    text: modelData.label
                                    palette.windowText: window.textPrimary
                                    enabled: modelData.locked !== true
                                    checked: modelData.checked === true
                                    onToggled: {
                                        var next = ingestSection.ingestWanted
                                        next[modelData.key] = checked
                                        ingestSection.ingestWanted = next
                                    }
                                }
                                Text { text: modelData.hint; color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true; leftPadding: 28 }
                                Text { visible: modelData.locked === true; text: suiteBackend.uiText("LBL_SECURITY_INGEST_LOCKED"); color: window.amber; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true; leftPadding: 28 }
                            }
                        }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_INGEST_KEYS"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(10) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_ING_KEYS");
                            id: ingestKeysField
                            objectName: "securityIngestKeysFile"
                            Layout.fillWidth: true
                            maximumLength: 64
                            enabled: suiteBackend.securityView.ingestKeysLocked !== true
                            text: suiteBackend.securityView.ingestKeysFile
                            color: window.textPrimary
                            background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                        }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_INGEST_KEYS_HINT"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: !suiteBackend.ingestKeysFileAcceptable(ingestSection.ingestWanted, ingestKeysField.text); objectName: "securityIngestKeysInvalid"; text: suiteBackend.uiText("LBL_SECURITY_INGEST_KEYS_INVALID"); color: "#ee6b80"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.securityView.ingestRestart !== ""; text: suiteBackend.securityView.ingestRestart; color: window.amber; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SW_SAVE");
                            objectName: "securityIngestSave"
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: suiteBackend.ingestKeysFileAcceptable(ingestSection.ingestWanted, ingestKeysField.text)
                            onClicked: {
                                var wanted = ingestSection.ingestWanted
                                var keys = ingestKeysField.text
                                var send = function() { ingestSection.ingestWanted = ({}); suiteBackend.saveIngestOptions(wanted, keys) }
                                if (suiteBackend.ingestNeedsConfirmation(wanted, keys))
                                    window.requestConfirm(suiteBackend.uiText("TITLE_SECURITY_INGEST"), suiteBackend.uiText("MSG_SECURITY_INGEST_CONFIRM"), send)
                                else
                                    send()
                            }
                        }
                    }
                    ColumnLayout {
                        objectName: "developerNodeStatusPanel"
                        visible: suiteBackend.securityView.available === true
                        Layout.fillWidth: true
                        spacing: 4
                        Text { text: suiteBackend.uiText("DEVNODE_TITLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        Text { text: suiteBackend.uiText("DEVNODE_DESC"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.developerNodesView.problem !== ""; objectName: "developerNodeProblem"; text: suiteBackend.developerNodesView.problem; color: "#8a97a8"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: suiteBackend.developerNodesView.none === true; text: suiteBackend.uiText("DEVNODE_NONE"); color: "#556070"; font.pixelSize: window.fs(10) }
                        Repeater {
                            model: suiteBackend.developerNodesView.rows
                            delegate: ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 1
                                Text { text: modelData.title; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(10) }
                                Text { text: modelData.received; color: "#556070"; font.pixelSize: window.fs(9) }
                                Text { text: modelData.fields; color: "#8a97a8"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true; textFormat: Text.PlainText }
                            }
                        }
                        Text { visible: suiteBackend.developerNodesView.chain !== ""; objectName: "developerNodeChain"; text: suiteBackend.developerNodesView.chain; color: suiteBackend.developerNodesView.chainOk === true ? window.green : "#ee6b80"; font.pixelSize: window.fs(10); font.bold: true; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        RowLayout {
                            spacing: 8
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_GEN_REFRESH"); objectName: "developerNodeRefresh"; text: suiteBackend.uiText("DEVNODE_REFRESH"); onClicked: suiteBackend.refreshDeveloperNodes(false) }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_DN_VERIFY"); objectName: "developerNodeVerify"; text: suiteBackend.uiText("DEVNODE_VERIFY"); onClicked: suiteBackend.refreshDeveloperNodes(true) }
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.securityView.connectionsAvailable === true
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_SECURITY_CONNECTIONS"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_CONN_RECORD");
                            id: connectionsRecordBox
                            objectName: "securityConnectionsRecordBox"
                            text: suiteBackend.uiText("LBL_SECURITY_CONNECTIONS_RECORD")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.connectionsRecordLocked
                            checked: suiteBackend.securityView.connectionsRecord === true
                        }
                        Text { text: suiteBackend.securityView.connectionsRecordSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_CONNECTIONS_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_CONN_SAVE");
                            objectName: "securityConnectionsSave"
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: !suiteBackend.securityView.connectionsRecordLocked
                            onClicked: {
                                var record = connectionsRecordBox.checked
                                if (suiteBackend.connectionsNeedsConfirmation(record))
                                    window.requestConfirm(suiteBackend.uiText("TITLE_SECURITY_CONNECTIONS"), suiteBackend.uiText("MSG_SECURITY_CONNECTIONS_CONFIRM"), function() { suiteBackend.saveConnectionsOptions(record) })
                                else
                                    suiteBackend.saveConnectionsOptions(record)
                            }
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.securityView.exposureAvailable === true
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_SECURITY_EXPOSURE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_EXP_CAMERA");
                            id: exposureCameraBox
                            objectName: "securityExposureCameraBox"
                            text: suiteBackend.uiText("LBL_SECURITY_EXPOSURE_CAMERA")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.exposureCameraOpenLocked
                            checked: suiteBackend.securityView.exposureCameraOpen === true
                        }
                        Text { text: suiteBackend.securityView.exposureCameraOpenSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_EXP_WSTOKEN");
                            id: exposureWsBox
                            objectName: "securityExposureWsBox"
                            text: suiteBackend.uiText("LBL_SECURITY_EXPOSURE_WS")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.exposureWsQueryTokenLocked
                            checked: suiteBackend.securityView.exposureWsQueryToken === true
                        }
                        Text { text: suiteBackend.securityView.exposureWsQueryTokenSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_EXP_REDACT");
                            id: exposureLogBox
                            objectName: "securityExposureLogBox"
                            text: suiteBackend.uiText("LBL_SECURITY_EXPOSURE_LOG")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.exposureLogRedactionLocked
                            checked: suiteBackend.securityView.exposureLogRedaction === true
                        }
                        Text { text: suiteBackend.securityView.exposureLogRedactionSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_EXP_VOICESIG");
                            id: exposureVoiceBox
                            objectName: "securityExposureVoiceBox"
                            text: suiteBackend.uiText("LBL_SECURITY_EXPOSURE_VOICE")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.exposureVoiceSignatureLocked
                            checked: suiteBackend.securityView.exposureVoiceSignature === true
                        }
                        Text { text: suiteBackend.securityView.exposureVoiceSignatureSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_EXPOSURE_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_EXPOSURE_SAVE");
                            objectName: "securityExposureSave"
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: !(suiteBackend.securityView.exposureCameraOpenLocked && suiteBackend.securityView.exposureWsQueryTokenLocked && suiteBackend.securityView.exposureLogRedactionLocked && suiteBackend.securityView.exposureVoiceSignatureLocked)
                            onClicked: {
                                var camera = exposureCameraBox.checked, ws = exposureWsBox.checked, log = exposureLogBox.checked, voice = exposureVoiceBox.checked
                                if (suiteBackend.exposureNeedsConfirmation(camera, ws, log, voice))
                                    window.requestConfirm(suiteBackend.uiText("TITLE_SECURITY_EXPOSURE"), suiteBackend.uiText("MSG_SECURITY_EXPOSURE_CONFIRM"), function() { suiteBackend.saveExposureOptions(camera, ws, log, voice) })
                                else
                                    suiteBackend.saveExposureOptions(camera, ws, log, voice)
                            }
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.securityView.installAvailable === true
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_SECURITY_INSTALL"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_INST_CAMENV");
                            id: installCameraBox
                            objectName: "securityInstallCameraBox"
                            text: suiteBackend.uiText("LBL_SECURITY_INSTALL_CAMERA")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.installCameraCredentialsViaEnvLocked
                            checked: suiteBackend.securityView.installCameraCredentialsViaEnv === true
                        }
                        Text { text: suiteBackend.securityView.installCameraCredentialsViaEnvSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_INST_TLS");
                            id: installTlsBox
                            objectName: "securityInstallTlsBox"
                            text: suiteBackend.uiText("LBL_SECURITY_INSTALL_TLS")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.installNewInstallTlsLocked
                            checked: suiteBackend.securityView.installNewInstallTls === true
                        }
                        Text { text: suiteBackend.securityView.installNewInstallTlsSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_INSTALL_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_INSTALL_SAVE");
                            objectName: "securityInstallSave"
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: !(suiteBackend.securityView.installCameraCredentialsViaEnvLocked && suiteBackend.securityView.installNewInstallTlsLocked)
                            onClicked: {
                                var camera = installCameraBox.checked, tls = installTlsBox.checked
                                if (suiteBackend.installNeedsConfirmation(camera, tls))
                                    window.requestConfirm(suiteBackend.uiText("TITLE_SECURITY_INSTALL"), suiteBackend.uiText("MSG_SECURITY_INSTALL_CONFIRM"), function() { suiteBackend.saveInstallOptions(camera, tls) })
                                else
                                    suiteBackend.saveInstallOptions(camera, tls)
                            }
                        }
                    }
                    ColumnLayout {
                        visible: suiteBackend.securityView.mavlinkAvailable === true
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_SECURITY_MAVLINK"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_MAVLINK_KEY"); color: window.textPrimary; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_MAVLINK_KEY");
                            id: mavlinkKeyField
                            objectName: "securityMavlinkKey"
                            Layout.fillWidth: true
                            enabled: !suiteBackend.securityView.mavlinkKeyLocked
                            placeholderText: suiteBackend.uiText("PH_SECURITY_MAVLINK_KEY")
                            text: suiteBackend.securityView.mavlinkKey
                            color: window.textPrimary
                            background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                        }
                        Text { text: suiteBackend.securityView.mavlinkKeySource; color: "#556070"; font.pixelSize: window.fs(9) }
                        CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_MAVLINK_UNSIGNED");
                            id: mavlinkUnsignedBox
                            objectName: "securityMavlinkUnsignedBox"
                            text: suiteBackend.uiText("LBL_SECURITY_MAVLINK_UNSIGNED")
                            palette.windowText: window.textPrimary
                            enabled: !suiteBackend.securityView.mavlinkUnsignedLocked
                            checked: suiteBackend.securityView.mavlinkUnsigned === true
                        }
                        Text { text: suiteBackend.securityView.mavlinkUnsignedSource; color: "#556070"; font.pixelSize: window.fs(9) }
                        Text { text: suiteBackend.uiText("LBL_SECURITY_MAVLINK_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SRV_MAVLINK_SAVE");
                            objectName: "securityMavlinkSave"
                            text: suiteBackend.uiText("COMMON_SAVE")
                            enabled: !(suiteBackend.securityView.mavlinkKeyLocked && suiteBackend.securityView.mavlinkUnsignedLocked)
                            onClicked: {
                                var key = mavlinkKeyField.text, unsigned = mavlinkUnsignedBox.checked
                                if (suiteBackend.mavlinkNeedsConfirmation(key, unsigned))
                                    window.requestConfirm(suiteBackend.uiText("TITLE_SECURITY_MAVLINK"), suiteBackend.uiText("MSG_SECURITY_MAVLINK_CONFIRM"), function() { suiteBackend.saveMavlinkOptions(key, unsigned) })
                                else
                                    suiteBackend.saveMavlinkOptions(key, unsigned)
                            }
                        }
                        Text { text: suiteBackend.securityView.mavlinkStatus; color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    }
                }
            }
            Card {
                objectName: "firmwareSigningCard"
                Layout.fillWidth: true
                Layout.preferredHeight: firmwareSigningColumn.implicitHeight + 24
                ColumnLayout {
                    id: firmwareSigningColumn
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.margins: 12
                    spacing: 8
                    Text { text: suiteBackend.uiText("HEADING_FW_SIG"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                    Text { objectName: "firmwareSigningWarning"; visible: suiteBackend.firmwareSigningView.warning !== ""; text: suiteBackend.firmwareSigningView.warning; color: "#ee6b80"; wrapMode: Text.WordWrap; Layout.fillWidth: true; font.pixelSize: window.fs(10); font.bold: true }
                    CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_FWSIG");
                        objectName: "firmwareSigningVerifyBox"
                        text: suiteBackend.uiText("LBL_FW_SIG_VERIFY")
                        palette.windowText: window.textPrimary
                        checked: suiteBackend.firmwareSigningView.verify === true
                        onClicked: {
                            var wanted = checked
                            checked = Qt.binding(function() { return suiteBackend.firmwareSigningView.verify === true })
                            if (suiteBackend.firmwareSigningNeedsConfirmation(wanted))
                                window.requestConfirm(suiteBackend.uiText("TITLE_FW_SIG_OFF"), suiteBackend.uiText("MSG_FW_SIG_OFF_CONFIRM"), function() { suiteBackend.setFirmwareSigningVerify(false) })
                            else
                                suiteBackend.setFirmwareSigningVerify(wanted)
                        }
                    }
                    Text { text: suiteBackend.uiText("LBL_FW_SIG_KEY_FILE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_FWKEY");
                            id: firmwareKeyFileField
                            objectName: "firmwareSigningKeyFile"
                            Layout.fillWidth: true
                            placeholderText: suiteBackend.uiText("PH_FW_SIG_KEY_FILE")
                            text: suiteBackend.firmwareSigningView.keyFile
                            color: window.textPrimary
                            background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                        }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_FWKEY_SAVE"); objectName: "firmwareSigningKeyFileSave"; text: suiteBackend.uiText("COMMON_SAVE"); onClicked: suiteBackend.setFirmwareSigningKeyFile(firmwareKeyFileField.text) }
                    }
                    Text { objectName: "firmwareSigningKeyStatus"; text: suiteBackend.firmwareSigningView.keyStatus; color: suiteBackend.firmwareSigningView.keyOk === true ? window.green : window.amber; wrapMode: Text.WordWrap; Layout.fillWidth: true; font.pixelSize: window.fs(10); font.bold: true }
                    Text { visible: suiteBackend.firmwareSigningView.fingerprint !== ""; text: suiteBackend.uiText("LBL_FW_SIG_FINGERPRINT"); color: window.textPrimary; font.pixelSize: window.fs(10) }
                    Text { objectName: "firmwareSigningFingerprint"; visible: suiteBackend.firmwareSigningView.fingerprint !== ""; text: suiteBackend.firmwareSigningView.fingerprint; color: window.textPrimary; font.family: "monospace"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Text { text: suiteBackend.firmwareSigningView.configFile; color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WrapAnywhere; Layout.fillWidth: true }
                    Text { text: suiteBackend.uiText("LBL_FW_SIG_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                }
            }
            Card {
                objectName: "tlsPinningCard"
                Layout.fillWidth: true
                Layout.preferredHeight: tlsPinningColumn.implicitHeight + 24
                ColumnLayout {
                    id: tlsPinningColumn
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.margins: 12
                    spacing: 8
                    Text { text: suiteBackend.uiText("HEADING_TLS_PIN"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                    CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TLSPIN");
                        objectName: "tlsPinningEnabledBox"
                        text: suiteBackend.uiText("LBL_TLS_PIN_ENABLE")
                        palette.windowText: window.textPrimary
                        checked: suiteBackend.tlsPinningView.enabled === true
                        onClicked: {
                            var wanted = checked
                            checked = Qt.binding(function() { return suiteBackend.tlsPinningView.enabled === true })
                            suiteBackend.setTlsPinningEnabled(wanted)
                        }
                    }
                    Repeater {
                        model: suiteBackend.tlsPinningView.servers
                        delegate: RowLayout {
                            Layout.fillWidth: true
                            spacing: 6
                            Text { text: modelData.address + "  " + modelData.fingerprint; color: window.textPrimary; font.family: "monospace"; font.pixelSize: window.fs(10); wrapMode: Text.WrapAnywhere; Layout.fillWidth: true }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_UNPIN"); text: suiteBackend.uiText("BTN_TLS_UNPIN"); onClicked: suiteBackend.unpinServer(modelData.address) }
                        }
                    }
                    Text { visible: (suiteBackend.tlsPinningView.servers || []).length === 0; text: suiteBackend.uiText("TLS_PIN_NONE"); color: window.muted; font.pixelSize: window.fs(10) }
                    Text { text: suiteBackend.uiText("LBL_TLS_PIN_ADDRESS"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                    TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PINADDR");
                        id: tlsPinAddressField
                        objectName: "tlsPinningAddress"
                        Layout.fillWidth: true
                        placeholderText: suiteBackend.uiText("PH_TLS_PIN_ADDRESS")
                        color: window.textPrimary
                        background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                    }
                    Text { text: suiteBackend.uiText("LBL_TLS_PIN_FINGERPRINT"); color: window.textPrimary; font.pixelSize: window.fs(10) }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PINFP");
                            id: tlsPinFingerprintField
                            objectName: "tlsPinningFingerprint"
                            Layout.fillWidth: true
                            color: window.textPrimary
                            background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                        }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PIN"); objectName: "tlsPinningPin"; text: suiteBackend.uiText("BTN_TLS_PIN"); onClicked: suiteBackend.pinServerCertificate(tlsPinAddressField.text, tlsPinFingerprintField.text) }
                    }
                    Text { text: suiteBackend.tlsPinningView.configFile; color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WrapAnywhere; Layout.fillWidth: true }
                    Text { text: suiteBackend.uiText("LBL_TLS_PIN_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                }
            }
            Card {
                visible: suiteBackend.totpStep !== "none"
                objectName: "totpCard"
                Layout.fillWidth: true
                Layout.preferredHeight: totpColumn.implicitHeight + 24
                ColumnLayout {
                    id: totpColumn
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.margins: 12
                    spacing: 8
                    Text { text: suiteBackend.uiText("HEADING_TOTP"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                    Text { text: suiteBackend.uiText("TOTP_INTRO"); color: window.muted; wrapMode: Text.WordWrap; Layout.fillWidth: true; font.pixelSize: window.fs(10) }
                    Text { visible: suiteBackend.totpError !== ""; objectName: "totpError"; text: suiteBackend.totpError; color: "#ee6b80"; wrapMode: Text.WordWrap; Layout.fillWidth: true; font.pixelSize: window.fs(10); font.bold: true }
                    Text { visible: suiteBackend.totpMessage !== ""; text: suiteBackend.totpMessage; color: window.green; wrapMode: Text.WordWrap; Layout.fillWidth: true; font.pixelSize: window.fs(10); font.bold: true }
                    Text { visible: suiteBackend.totpStep === "loading"; text: suiteBackend.uiText("TOTP_LOADING"); color: window.muted; font.pixelSize: window.fs(10) }
                    Text { visible: suiteBackend.totpStep === "unsupported"; text: suiteBackend.uiText("TOTP_ERR_UNSUPPORTED"); color: window.amber; wrapMode: Text.WordWrap; Layout.fillWidth: true; font.pixelSize: window.fs(10) }
                    Text { visible: suiteBackend.totpStep === "off" || suiteBackend.totpStep === "on"; text: suiteBackend.totpStatusText; color: suiteBackend.totpStep === "on" ? window.green : window.muted; font.pixelSize: window.fs(10); font.bold: true }
                    Text { objectName: "totpRecoveryLowText"; visible: suiteBackend.totpRecoveryLow; text: suiteBackend.totpRecoveryHint; color: window.amber; wrapMode: Text.WordWrap; Layout.fillWidth: true; font.pixelSize: window.fs(10) }

                    ColumnLayout {
                        visible: suiteBackend.totpStep === "off" || suiteBackend.totpStep === "on"
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("TOTP_PASSWORD"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MYPASS");
                            id: totpPasswordField
                            objectName: "totpPasswordField"
                            Layout.fillWidth: true
                            echoMode: pwEye4.revealed ? TextInput.Normal : TextInput.Password
                            rightPadding: 44
                            EyeButton { id: pwEye4 }
                            color: window.textPrimary
                            background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                        }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TP_START");
                            objectName: "totpStartButton"
                            visible: suiteBackend.totpStep === "off"
                            text: suiteBackend.uiText("TOTP_START")
                            enabled: !suiteBackend.totpBusy && totpPasswordField.text !== ""
                            onClicked: { suiteBackend.startTotp(totpPasswordField.text); totpPasswordField.text = "" }
                        }
                        Text { visible: suiteBackend.totpStep === "on"; text: suiteBackend.uiText("TOTP_TURN_OFF_CODE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TP_CODE_OR_REC");
                            id: totpOffCodeField
                            objectName: "totpOffCodeField"
                            visible: suiteBackend.totpStep === "on"
                            Layout.fillWidth: true
                            color: window.textPrimary
                            background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                        }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TP_OFF");
                            objectName: "totpDisableButton"
                            visible: suiteBackend.totpStep === "on"
                            text: suiteBackend.uiText("TOTP_TURN_OFF")
                            enabled: !suiteBackend.totpBusy && totpPasswordField.text !== "" && totpOffCodeField.text !== ""
                            onClicked: { suiteBackend.disableTotp(totpPasswordField.text, totpOffCodeField.text); totpPasswordField.text = ""; totpOffCodeField.text = "" }
                        }
                        Text { visible: suiteBackend.totpStep === "on"; text: suiteBackend.uiText("TOTP_REGENERATE_HELP"); color: window.muted; wrapMode: Text.WordWrap; Layout.fillWidth: true; font.pixelSize: window.fs(10) }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TP_REGEN");
                            objectName: "totpRegenerateButton"
                            visible: suiteBackend.totpStep === "on"
                            text: suiteBackend.uiText("TOTP_REGENERATE")
                            enabled: !suiteBackend.totpBusy && totpPasswordField.text !== "" && totpOffCodeField.text !== ""
                            onClicked: { suiteBackend.regenerateTotp(totpPasswordField.text, totpOffCodeField.text); totpPasswordField.text = ""; totpOffCodeField.text = "" }
                        }
                    }

                    ColumnLayout {
                        visible: suiteBackend.totpStep === "enrolling"
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("TOTP_SCAN"); color: window.muted; wrapMode: Text.WordWrap; Layout.fillWidth: true; font.pixelSize: window.fs(10) }
                        Canvas {
                            id: totpQrCanvas
                            objectName: "totpQrCanvas"
                            visible: !suiteBackend.totpQr.tooLong
                            Layout.preferredWidth: 176
                            Layout.preferredHeight: 176
                            property var modules: suiteBackend.totpQr.modules
                            onModulesChanged: requestPaint()
                            onPaint: {
                                var ctx = getContext("2d")
                                ctx.fillStyle = "#ffffff"
                                ctx.fillRect(0, 0, width, height)
                                var rows = modules
                                if (!rows || rows.length === 0) return
                                var side = suiteBackend.totpQr.size
                                var cell = width / side
                                ctx.fillStyle = "#000000"
                                for (var r = 0; r < rows.length; r++)
                                    for (var c = 0; c < rows[r].length; c++)
                                        if (rows[r].charAt(c) === "1")
                                            ctx.fillRect((c + 4) * cell, (r + 4) * cell, Math.ceil(cell), Math.ceil(cell))
                            }
                        }
                        Text { visible: suiteBackend.totpQr.tooLong === true; text: suiteBackend.uiText("TOTP_QR_TOO_LONG"); color: window.amber; wrapMode: Text.WordWrap; Layout.fillWidth: true; font.pixelSize: window.fs(10) }
                        Text { text: suiteBackend.uiText("COMMON_KEY"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        Text { objectName: "totpKeyText"; text: suiteBackend.totpKey; color: window.cyan; font.family: "Cascadia Mono"; font.pixelSize: window.fs(13); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TP_COPY"); text: suiteBackend.uiText("TOTP_COPY"); onClicked: suiteBackend.copyTotpKey() }
                        Text { text: suiteBackend.uiText("TOTP_CODE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TP_CODE");
                            id: totpCodeField
                            objectName: "totpCodeField"
                            Layout.fillWidth: true
                            inputMethodHints: Qt.ImhDigitsOnly
                            color: window.textPrimary
                            background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                        }
                        RowLayout {
                            spacing: 8
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TP_CONFIRM");
                                objectName: "totpConfirmButton"
                                text: suiteBackend.uiText("TOTP_CONFIRM")
                                enabled: !suiteBackend.totpBusy && totpCodeField.text !== ""
                                onClicked: { suiteBackend.confirmTotp(totpCodeField.text); totpCodeField.text = "" }
                            }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TP_CANCEL"); text: suiteBackend.uiText("COMMON_CANCEL"); onClicked: suiteBackend.cancelTotp() }
                        }
                    }

                    ColumnLayout {
                        visible: suiteBackend.totpStep === "recovery"
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: suiteBackend.uiText("TOTP_RECOVERY_TITLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                        Text { text: suiteBackend.uiText("TOTP_RECOVERY_HINT"); color: window.amber; wrapMode: Text.WordWrap; Layout.fillWidth: true; font.pixelSize: window.fs(10) }
                        Repeater {
                            model: suiteBackend.totpRecovery
                            delegate: Text { required property var modelData; text: modelData; color: window.cyan; font.family: "Cascadia Mono"; font.pixelSize: window.fs(13) }
                        }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TP_SAVED"); objectName: "totpRecoverySavedButton"; text: suiteBackend.uiText("TOTP_RECOVERY_SAVED"); onClicked: suiteBackend.finishTotp() }
                    }
                }
            }            Item { Layout.fillHeight: true }
        }
        }
    }

    component EsStatBox: Card {
        id: esStatBoxRoot
        property string caption: ""
        property string value: ""
        Layout.preferredWidth: 90
        Layout.preferredHeight: 50
        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 8
            spacing: 2
            Text { text: esStatBoxRoot.caption; color: window.muted; font.pixelSize: window.fs(8); font.bold: true }
            Text { text: esStatBoxRoot.value; color: window.textPrimary; font.pixelSize: window.fs(16); font.bold: true }
        }
    }

    Component {
        id: ecosystemServicesComponent
        ColumnLayout {
            width: contentLoader.width
            spacing: 10
            RowLayout {
                Layout.fillWidth: true
                Text { text: suiteBackend.uiText("HEADING_ECOSYSTEM_SERVICES"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
                Item { Layout.fillWidth: true }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_GEN_REFRESH");
                    text: suiteBackend.esRefreshing ? "..." : suiteBackend.uiText("BTN_REFRESH")
                    enabled: !suiteBackend.esRefreshing
                    onClicked: suiteBackend.refreshEcosystemServices()
                }
            }
            Text { text: suiteBackend.esStatusText; color: window.muted; font.pixelSize: window.fs(11) }
            RowLayout {
                visible: suiteBackend.esShowStats
                spacing: 8
                EsStatBox { caption: suiteBackend.uiText("LBL_SERVICES_STAT_TOTAL"); value: suiteBackend.esStats.total }
                EsStatBox { caption: suiteBackend.uiText("LBL_SERVICES_STAT_LIVE"); value: suiteBackend.esStats.live }
                EsStatBox { caption: suiteBackend.uiText("LBL_SERVICES_STAT_FAMILIES"); value: suiteBackend.esStats.families }
                EsStatBox { caption: suiteBackend.uiText("LBL_SERVICES_STAT_RUNNING"); value: suiteBackend.esStats.running }
                EsStatBox { caption: suiteBackend.uiText("LBL_SERVICES_STAT_STOPPED"); value: suiteBackend.esStats.stopped }
                EsStatBox { caption: suiteBackend.uiText("LBL_SERVICES_STAT_ERROR"); value: suiteBackend.esStats.error }
                EsStatBox { caption: suiteBackend.uiText("LBL_SERVICES_STAT_NA"); value: suiteBackend.esStats.na }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 6
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_ES_SEARCH");
                    placeholderText: suiteBackend.uiText("SERVICES_SEARCH_PLACEHOLDER")
                    color: window.textPrimary
                    Layout.preferredWidth: 220
                    background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                    onTextChanged: suiteBackend.setEsSearch(text)
                }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_ES_ALLFAM");
                    text: suiteBackend.uiText("SERVICES_ALL_FAMILIES")
                    checkable: true
                    checked: suiteBackend.esFamilyFilter === ""
                    onClicked: suiteBackend.setEsFamilyFilter("")
                }
                Repeater {
                    model: suiteBackend.esFamilies
                    delegate: Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_ES_FAM");
                        required property string modelData
                        text: modelData
                        checkable: true
                        checked: suiteBackend.esFamilyFilter === modelData
                        onClicked: suiteBackend.setEsFamilyFilter(modelData)
                    }
                }
            }
            Flickable {
                Layout.fillWidth: true
                Layout.fillHeight: true
                contentWidth: width
                contentHeight: esColumn.implicitHeight
                clip: true
                ColumnLayout {
                    id: esColumn
                    width: parent.width
                    spacing: 10
                    Repeater {
                        model: suiteBackend.esGroups
                        delegate: ColumnLayout {
                            required property var modelData
                            Layout.fillWidth: true
                            spacing: 6
                            Text { text: modelData.family + "  (" + modelData.count + ")"; color: window.muted; font.bold: true; font.pixelSize: window.fs(10) }
                            GridLayout {
                                columns: 3
                                columnSpacing: 8
                                rowSpacing: 8
                                Layout.fillWidth: true
                                Repeater {
                                    model: modelData.cards
                                    delegate: Card {
                                        id: serviceCard
                                        required property var modelData
                                        Layout.preferredWidth: 260
                                        Layout.preferredHeight: 110
                                        ColumnLayout {
                                            anchors.fill: parent
                                            anchors.margins: 10
                                            spacing: 4
                                            RowLayout {
                                                Layout.fillWidth: true
                                                // Explicit, not left implicit - several real service names in
                                                // this family (HYDRA-UMC-VISUAL-SERVOING-API,
                                                // HYDRA-UMC-SYNTHETIC-DATA-GEN, ...) genuinely wrap to 2 lines
                                                // at this card's own fixed width. A RowLayout doesn't know a
                                                // wrapped Text's real height until after it's already assigned
                                                // that Text its final fillWidth-stretched width, so without this
                                                // it sized itself off the name's un-wrapped single-line height
                                                // and the second line spilled down over the description text
                                                // below it.
                                                Layout.preferredHeight: Math.max(serviceNameText.implicitHeight, healthBadge.implicitHeight)
                                                Text { id: serviceNameText; text: serviceCard.modelData.name; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11); Layout.fillWidth: true; wrapMode: Text.WordWrap }
                                                Rectangle {
                                                    id: healthBadge
                                                    radius: 6
                                                    implicitWidth: badgeCol.implicitWidth + 12
                                                    implicitHeight: badgeCol.implicitHeight + 6
                                                    color: serviceCard.modelData.healthColorBg
                                                    border.width: 1
                                                    border.color: serviceCard.modelData.healthColorBorder
                                                    ColumnLayout {
                                                        id: badgeCol
                                                        anchors.centerIn: parent
                                                        spacing: 0
                                                        Text { text: "● " + serviceCard.modelData.badgeText; color: serviceCard.modelData.healthColor; font.bold: true; font.pixelSize: window.fs(8) }
                                                        Text { visible: serviceCard.modelData.version !== ""; text: serviceCard.modelData.version; color: serviceCard.modelData.healthColor; font.bold: true; font.pixelSize: window.fs(12); font.family: "Cascadia Mono" }
                                                    }
                                                }
                                            }
                                            RowLayout {
                                                spacing: 8
                                                Text { visible: serviceCard.modelData.stack !== ""; text: serviceCard.modelData.stack; color: serviceCard.modelData.stackColor; font.bold: true; font.pixelSize: window.fs(8) }
                                                Text { visible: serviceCard.modelData.maturity !== ""; text: serviceCard.modelData.maturity; color: "#556070"; font.bold: true; font.pixelSize: window.fs(8) }
                                                Item { Layout.fillWidth: true }
                                            }
                                            Text {
                                                visible: serviceCard.modelData.hostPort !== "" || serviceCard.modelData.pidText !== ""
                                                text: [serviceCard.modelData.hostPort, serviceCard.modelData.pidText].filter(function(s) { return s !== "" }).join("  ")
                                                color: "#556070"
                                                font.family: "Cascadia Mono"
                                                font.pixelSize: window.fs(9)
                                            }
                                            RowLayout {
                                                visible: serviceCard.modelData.canControl
                                                spacing: 6
                                                Text {
                                                    visible: serviceCard.modelData.actioning
                                                    text: suiteBackend.uiText("LBL_SERVICES_ACTION_PENDING")
                                                    color: window.muted
                                                    font.pixelSize: window.fs(8)
                                                    font.bold: true
                                                }
                                                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SVCSTART");
                                                    visible: !serviceCard.modelData.actioning
                                                    text: suiteBackend.uiText("BTN_SERVICES_START")
                                                    implicitHeight: 22
                                                    contentItem: Text { text: suiteBackend.uiText("BTN_SERVICES_START"); color: "#4caf50"; font.pixelSize: window.fs(9) }
                                                    onClicked: suiteBackend.runEsServiceAction(serviceCard.modelData.unit, "start")
                                                }
                                                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SVCSTOP");
                                                    visible: !serviceCard.modelData.actioning
                                                    implicitHeight: 22
                                                    contentItem: Text { text: suiteBackend.uiText("BTN_SERVICES_STOP"); color: "#e05050"; font.pixelSize: window.fs(9) }
                                                    onClicked: window.requestConfirm(
                                                        suiteBackend.uiText("TITLE_SERVICES_CONFIRM_STOP"),
                                                        suiteBackend.uiText("MSG_SERVICES_CONFIRM_STOP").replace("{name}", serviceCard.modelData.name),
                                                        function() { suiteBackend.runEsServiceAction(serviceCard.modelData.unit, "stop") })
                                                }
                                                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SVCRESTART");
                                                    visible: !serviceCard.modelData.actioning
                                                    implicitHeight: 22
                                                    contentItem: Text { text: suiteBackend.uiText("BTN_SERVICES_RESTART"); color: "#4fc3f7"; font.pixelSize: window.fs(9) }
                                                    onClicked: window.requestConfirm(
                                                        suiteBackend.uiText("TITLE_SERVICES_CONFIRM_RESTART"),
                                                        suiteBackend.uiText("MSG_SERVICES_CONFIRM_RESTART").replace("{name}", serviceCard.modelData.name),
                                                        function() { suiteBackend.runEsServiceAction(serviceCard.modelData.unit, "restart") })
                                                }
                                            }
                                            Text {
                                                visible: serviceCard.modelData.errorText !== ""
                                                text: serviceCard.modelData.errorText
                                                color: "#e05050"
                                                font.pixelSize: window.fs(8)
                                                wrapMode: Text.WordWrap
                                                Layout.fillWidth: true
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                    Text {
                        visible: suiteBackend.esGroups.length === 0
                        text: suiteBackend.uiText("MSG_ES_NONE")
                        color: "#556070"
                        font.pixelSize: window.fs(11)
                    }
                }
            }
            Text {
                text: suiteBackend.uiText("MSG_ES_NO_CONTROL")
                color: "#556070"
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
                font.pixelSize: window.fs(9)
            }
        }
    }

    Component {
        id: ecosystemTelemetryComponent
        ColumnLayout {
            id: telemetryRoot
            width: contentLoader.width
            spacing: 10
            property bool isAggregate: modeCombo.currentIndex === 1

            function runQuery() {
                suiteBackend.runTelemetryQuery(
                    telemetryRoot.isAggregate ? "aggregate" : "query",
                    sourceIdField.text, kindField.text, fieldField.text,
                    startField.text, endField.text, bucketField.text, aggCombo.currentText)
            }

            Text { text: suiteBackend.uiText("HEADING_ECOSYSTEM_TELEMETRY"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
            GridLayout {
                columns: 2
                columnSpacing: 8
                rowSpacing: 6
                Text { text: suiteBackend.uiText("LBL_TELEMETRY_MODE"); color: window.muted; font.pixelSize: window.fs(10) }
                ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TE_MODE_AGG");
                    id: modeCombo
                    Layout.preferredWidth: 200
                    model: [suiteBackend.uiText("TELEMETRY_MODE_QUERY"), suiteBackend.uiText("TELEMETRY_MODE_AGGREGATE")]
                }
                Text { text: suiteBackend.uiText("LBL_TELEMETRY_SOURCE_ID"); color: window.muted; font.pixelSize: window.fs(10) }
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TE_SOURCE"); id: sourceIdField; color: window.textPrimary; Layout.preferredWidth: 220; background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder } }
                Text { text: suiteBackend.uiText("LBL_TELEMETRY_KIND"); color: window.muted; font.pixelSize: window.fs(10) }
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TE_KIND"); id: kindField; color: window.textPrimary; Layout.preferredWidth: 220; background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder } }
                Text { text: suiteBackend.uiText("LBL_TELEMETRY_FIELD"); color: window.muted; font.pixelSize: window.fs(10) }
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TE_FIELD"); id: fieldField; color: window.textPrimary; Layout.preferredWidth: 220; background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder } }
                Text { visible: telemetryRoot.isAggregate; text: suiteBackend.uiText("LBL_TELEMETRY_BUCKET_MS"); color: window.muted; font.pixelSize: window.fs(10) }
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TE_BUCKET"); id: bucketField; visible: telemetryRoot.isAggregate; text: "60000"; color: window.textPrimary; Layout.preferredWidth: 120; background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder } }
                Text { visible: telemetryRoot.isAggregate; text: suiteBackend.uiText("LBL_TELEMETRY_AGG"); color: window.muted; font.pixelSize: window.fs(10) }
                ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TE_AGG"); id: aggCombo; visible: telemetryRoot.isAggregate; model: suiteBackend.telemetryAggregates; Layout.preferredWidth: 120 }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 6
                Text { text: suiteBackend.uiText("LBL_TELEMETRY_RANGE"); color: window.muted; font.pixelSize: window.fs(10) }
                Repeater {
                    model: suiteBackend.telemetryRangePresets
                    delegate: Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TE_PRESET");
                        required property var modelData
                        text: modelData.label
                        implicitWidth: 48
                        onClicked: {
                            var now = Date.now()
                            startField.text = String(now - modelData.ms)
                            endField.text = String(now)
                        }
                    }
                }
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TE_START"); id: startField; placeholderText: suiteBackend.uiText("LBL_TELEMETRY_START"); color: window.textPrimary; Layout.preferredWidth: 140; background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder } }
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TE_END"); id: endField; placeholderText: suiteBackend.uiText("LBL_TELEMETRY_END"); color: window.textPrimary; Layout.preferredWidth: 140; background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder } }
            }
            RowLayout {
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TE_RUN");
                    text: suiteBackend.telemetryRunning ? "..." : suiteBackend.uiText("BTN_RUN_QUERY")
                    enabled: !suiteBackend.telemetryRunning
                    onClicked: telemetryRoot.runQuery()
                }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TE_CSV"); objectName: "telemetryCsvButton"; text: suiteBackend.uiText("BTN_SAVE_CSV"); enabled: suiteBackend.telemetryCanExport; onClicked: telemetryCsvDialog.open() }
                FileDialog {
                    options: FileDialog.DontUseNativeDialog
                    popupType: Popup.Item
                    id: telemetryCsvDialog
                    title: suiteBackend.uiText("BTN_SAVE_CSV")
                    fileMode: FileDialog.SaveFile
                    nameFilters: ["CSV (*.csv)"]
                    onAccepted: suiteBackend.exportTelemetryCsv(selectedFile.toString())
                }
            }
            Text { text: suiteBackend.telemetryStatusText; color: window.muted; font.pixelSize: window.fs(11) }
            RowLayout {
                visible: suiteBackend.telemetryShowStats
                spacing: 8
                EsStatBox { caption: suiteBackend.uiText("LBL_TELEMETRY_STAT_MIN"); value: suiteBackend.telemetryStats.min || "" }
                EsStatBox { caption: suiteBackend.uiText("LBL_TELEMETRY_STAT_MAX"); value: suiteBackend.telemetryStats.max || "" }
                EsStatBox { caption: suiteBackend.uiText("LBL_TELEMETRY_STAT_AVG"); value: suiteBackend.telemetryStats.avg || "" }
                EsStatBox { caption: suiteBackend.uiText("LBL_TELEMETRY_STAT_COUNT"); value: suiteBackend.telemetryStats.count || "" }
            }
            Card {
                Layout.fillWidth: true
                Layout.preferredHeight: 280
                Canvas {
                    id: telemetryCanvas
                    anchors.fill: parent
                    anchors.margins: 12
                    Connections { target: suiteBackend; function onEcosystemChanged() { telemetryCanvas.requestPaint() } }
                    onPaint: {
                        var ctx = getContext("2d")
                        ctx.clearRect(0, 0, width, height)
                        ctx.strokeStyle = "#1e293b"
                        ctx.lineWidth = 1
                        for (var gy = 0; gy <= 4; gy++) {
                            var y = height * gy / 4
                            ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(width, y); ctx.stroke()
                        }
                        if (suiteBackend.telemetryChartMode === "line") {
                            var pts = suiteBackend.telemetryLinePoints
                            ctx.strokeStyle = "#38bdf8"
                            ctx.lineWidth = 2
                            ctx.beginPath()
                            for (var i = 0; i < pts.length; i++) {
                                var px = pts[i].nx * width
                                var py = height - pts[i].ny * height
                                if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py)
                            }
                            ctx.stroke()
                        } else if (suiteBackend.telemetryChartMode === "bar") {
                            var bars = suiteBackend.telemetryBars
                            var slot = width / Math.max(1, bars.length)
                            var barWidth = Math.max(2, slot * 0.6)
                            ctx.fillStyle = "#38bdf8"
                            for (var b = 0; b < bars.length; b++) {
                                var bh = bars[b].nh * height
                                var bx = b * slot + (slot - barWidth) / 2
                                ctx.fillRect(bx, height - bh, barWidth, bh)
                            }
                        }
                    }
                }
            }

            ColumnLayout {
                id: planRoot
                Layout.fillWidth: true
                visible: suiteBackend.planVisible
                spacing: 8
                property var cells: ["kind", "field", "raw", "bucket", "fineBucket", "rollupRetention", "fineRetention"]
                property var captions: ["PLAN_COL_KIND", "PLAN_COL_FIELD", "PLAN_COL_RAW", "PLAN_COL_BUCKET", "PLAN_COL_FINE", "PLAN_COL_KEEP", "PLAN_COL_FINE_KEEP"]
                Component.onCompleted: if (suiteBackend.planVisible) suiteBackend.loadDownsamplePlan()

                Text { text: suiteBackend.uiText("PLAN_TITLE"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
                Text { text: suiteBackend.uiText("PLAN_DESC"); color: window.muted; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text {
                    visible: suiteBackend.planFailureText !== ""
                    text: suiteBackend.planFailureText
                    color: "#fbbf24"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true
                }
                Text {
                    visible: suiteBackend.planNoticeText !== ""
                    text: suiteBackend.planNoticeText
                    color: "#34d399"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true
                }

                ColumnLayout {
                    visible: suiteBackend.planLoaded
                    Layout.fillWidth: true
                    spacing: 6

                    RowLayout {
                        spacing: 10
                        Text { text: suiteBackend.planModeText; color: suiteBackend.planAllowDelete && suiteBackend.planModeText === suiteBackend.uiText("PLAN_MODE_DELETE") ? "#f87171" : window.muted; font.bold: true; font.pixelSize: window.fs(11) }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_DP_RELOAD"); text: suiteBackend.uiText("PLAN_RELOAD"); enabled: !suiteBackend.planBusy; onClicked: suiteBackend.loadDownsamplePlan() }
                    }
                    Text { text: suiteBackend.uiText("PLAN_STRICT_NOTE"); color: window.muted; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6
                        Repeater { model: planRoot.captions; Text { text: suiteBackend.uiText(modelData); color: window.muted; font.pixelSize: window.fs(9); font.bold: true; Layout.fillWidth: true; Layout.preferredWidth: 90; elide: Text.ElideRight } }
                        Item { Layout.preferredWidth: 32; Layout.preferredHeight: 1 }
                    }
                    Repeater {
                        model: suiteBackend.planStructure
                        delegate: RowLayout {
                            id: planRow
                            property int rowIndex: modelData
                            Layout.fillWidth: true
                            spacing: 6
                            Repeater {
                                model: planRoot.cells
                                delegate: TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_DP_CELL");
                                    property string cellKey: modelData
                                    Layout.fillWidth: true
                                    Layout.preferredWidth: 90
                                    enabled: suiteBackend.planFineEnabled || (cellKey !== "fineBucket" && cellKey !== "fineRetention")
                                    color: window.textPrimary
                                    Component.onCompleted: text = suiteBackend.planCell(planRow.rowIndex, cellKey)
                                    onTextEdited: suiteBackend.setPlanCell(planRow.rowIndex, cellKey, text)
                                    background: Rectangle {
                                        radius: 8
                                        color: window.panelAlt
                                        border.width: 1
                                        border.color: (suiteBackend.planIssueLines, suiteBackend.planCellBad(planRow.rowIndex, cellKey)) ? "#f43f5e" : window.panelBorder
                                    }
                                }
                            }
                            Button { text: "x"; Layout.preferredWidth: 32; ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("PLAN_REMOVE_TIER"); onClicked: suiteBackend.removePlanTier(planRow.rowIndex) }
                        }
                    }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_DP_ADD"); text: suiteBackend.uiText("PLAN_ADD_TIER"); onClicked: suiteBackend.addPlanTier() }
                    Text { text: suiteBackend.uiText("PLAN_DURATION_HINT"); color: window.muted; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Text { visible: suiteBackend.planKnownKindsText !== ""; text: suiteBackend.planKnownKindsText; color: window.muted; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }

                    Text {
                        text: suiteBackend.planIssueSummary
                        color: suiteBackend.planValid ? "#34d399" : "#fb7185"
                        font.bold: true; font.pixelSize: window.fs(11)
                    }
                    Repeater {
                        model: suiteBackend.planIssueLines
                        Text { text: "- " + modelData; color: "#fda4af"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    }

                    CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_DP_DELETE");
                        text: suiteBackend.uiText("PLAN_DELETE_LABEL")
                        enabled: suiteBackend.planAllowDelete
                        checked: suiteBackend.planDeleteOn
                        onToggled: suiteBackend.setPlanDelete(checked)
                    }
                    Text { visible: !suiteBackend.planAllowDelete; text: suiteBackend.uiText("PLAN_DELETE_DISABLED"); color: window.muted; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Text { visible: suiteBackend.planAllowDelete && suiteBackend.planDeleteOn; text: suiteBackend.uiText("PLAN_DELETE_WARNING"); color: "#f87171"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }

                    Text { visible: suiteBackend.planEffectsText !== ""; text: suiteBackend.planEffectsText; color: window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }

                    RowLayout {
                        spacing: 8
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_DP_PREVIEW"); text: suiteBackend.uiText("PLAN_PREVIEW"); enabled: suiteBackend.planValid && !suiteBackend.planBusy; onClicked: suiteBackend.previewDownsamplePlan() }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_DP_SAVE"); text: suiteBackend.uiText("PLAN_SAVE"); enabled: suiteBackend.planCanSave; onClicked: suiteBackend.requestSaveDownsamplePlan() }
                    }
                    Card {
                        visible: suiteBackend.planConfirming
                        Layout.fillWidth: true
                        Layout.preferredHeight: confirmColumn.implicitHeight + 24
                        ColumnLayout {
                            id: confirmColumn
                            anchors.fill: parent
                            anchors.margins: 12
                            spacing: 8
                            Text { text: suiteBackend.uiText("PLAN_CONFIRM_TITLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(13) }
                            Text { text: suiteBackend.planConfirmText; color: window.muted; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            RowLayout {
                                spacing: 8
                                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MT_NO"); text: suiteBackend.uiText("PLAN_CONFIRM_CANCEL"); onClicked: suiteBackend.cancelSaveDownsamplePlan() }
                                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CD_OK"); text: suiteBackend.uiText("PLAN_CONFIRM_SAVE"); onClicked: suiteBackend.confirmSaveDownsamplePlan() }
                            }
                        }
                    }

                    Text { text: suiteBackend.uiText("PLAN_AUDIT_TITLE"); color: window.muted; font.bold: true; font.pixelSize: window.fs(10) }
                    Repeater {
                        model: suiteBackend.planAuditLines
                        Text { text: modelData; color: window.muted; font.pixelSize: window.fs(10); font.family: "Consolas" }
                    }
                }
            }
        }
    }

    Component {
        id: xyTableComponent
        ColumnLayout {
            id: xyTableRoot
            width: contentLoader.width
            spacing: 12

            RowLayout {
                Layout.fillWidth: true
                Text { text: suiteBackend.uiText("HEADING_XY_TABLE"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
                Item { Layout.fillWidth: true }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_XY_RESET"); text: suiteBackend.uiText("BTN_RESET_MODULE"); enabled: suiteBackend.xyCanReset; onClicked: window.requestConfirm(suiteBackend.uiText("BTN_RESET_MODULE"), suiteBackend.uiText("MSG_CONFIRM_RESET_MODULE"), function() { suiteBackend.resetXyTable() }, suiteBackend.uiText("BTN_RESET_MODULE")) }
                ComboBox {
                    ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_ROBOT")
                    id: xyRobotCombo
                    Layout.preferredWidth: 200
                    model: suiteBackend.xyRobotOptions
                    textRole: "label"
                    valueRole: "id"
                    Component.onCompleted: currentIndex = indexOfValue(suiteBackend.xySelectedRobotId)
                    Connections {
                        target: suiteBackend
                        function onXyTableChanged() {
                            var idx = xyRobotCombo.indexOfValue(suiteBackend.xySelectedRobotId)
                            if (idx !== xyRobotCombo.currentIndex) xyRobotCombo.currentIndex = idx
                        }
                    }
                    onActivated: suiteBackend.selectXyRobot(currentValue)
                }
            }

            ColumnLayout {
                visible: !suiteBackend.xyHasTable
                Layout.alignment: Qt.AlignHCenter
                Layout.topMargin: 40
                spacing: 8
                Text { text: suiteBackend.uiText("LBL_NO_MODULE_ASSIGNED").replace("{machine}", "XY Table"); color: window.textPrimary; font.bold: true; Layout.alignment: Qt.AlignHCenter }
                Text { text: suiteBackend.uiText("LBL_NO_MODULE_DESC"); color: window.muted; wrapMode: Text.WordWrap; Layout.preferredWidth: 320; horizontalAlignment: Text.AlignHCenter }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_XY_ADD"); text: suiteBackend.uiText("BTN_ENABLE_MODULE").replace("{machine}", "XY Table"); enabled: suiteBackend.xyHasRobot; onClicked: suiteBackend.enableXyTable(); Layout.alignment: Qt.AlignHCenter }
            }

            ColumnLayout {
                visible: suiteBackend.xyHasTable
                spacing: 10
                Card {
                    enabled: suiteBackend.xyTableControlsEnabled
                    Layout.fillWidth: true
                    Layout.preferredHeight: 110
                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 8
                        RowLayout {
                            Text { text: suiteBackend.uiText("GROUP_MODULE_SETTINGS"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12); Layout.fillWidth: true }
                            Button {
                                ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_XY_REMOVE")
                                id: xyRemoveButton
                                text: suiteBackend.uiText("BTN_REMOVE_MODULE")
                                contentItem: Text { text: xyRemoveButton.text; color: "#f43f5e" }
                                onClicked: suiteBackend.disableXyTable()
                            }
                        }
                        RowLayout {
                            spacing: 8
                            Text { text: suiteBackend.uiText("LBL_WIDTH_X"); color: window.muted; font.pixelSize: window.fs(10) }
                            SpinBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_XY_WIDTH"); id: widthSpin; from: 100; to: 5000; stepSize: 10; value: suiteBackend.xyWidth; editable: true; onValueModified: suiteBackend.setXyWidth(value) }
                            Text { text: suiteBackend.uiText("LBL_LENGTH_Y"); color: window.muted; font.pixelSize: window.fs(10) }
                            SpinBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_XY_LENGTH"); id: lengthSpin; from: 100; to: 5000; stepSize: 10; value: suiteBackend.xyLength; editable: true; onValueModified: suiteBackend.setXyLength(value) }
                        }
                    }
                }
                Card {
                    enabled: suiteBackend.xyTableControlsEnabled
                    Layout.fillWidth: true
                    Layout.preferredHeight: xyJogColumn.implicitHeight + 24
                    ColumnLayout {
                        id: xyJogColumn
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 8
                        Text { text: suiteBackend.uiText("GROUP_JOG_CONTROL"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                        RowLayout {
                            Text { text: suiteBackend.uiText("LBL_STEP"); color: window.muted; font.pixelSize: window.fs(10) }
                            ComboBox {
                                ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_XY_STEP")
                                id: stepCombo
                                Layout.preferredWidth: 100
                                model: suiteBackend.xyJogSteps.map(function(s) { return s + " mm" })
                                currentIndex: 4
                                onActivated: suiteBackend.setXyJogStep(suiteBackend.xyJogSteps[currentIndex])
                            }
                        }
                        RowLayout {
                            spacing: 24
                            ColumnLayout {
                                Text { text: suiteBackend.uiText("QT_XY_TABLE_X_AXIS"); color: window.muted; font.pixelSize: window.fs(10) }
                                Text { text: suiteBackend.xyPosX; color: "#f59e0b"; font.family: "Cascadia Mono"; font.pixelSize: window.fs(16) }
                                RowLayout {
                                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_XY_X_MINUS"); text: "◀"; onClicked: suiteBackend.jogXyTable("x", -1) }
                                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_XY_X_PLUS"); text: "▶"; onClicked: suiteBackend.jogXyTable("x", 1) }
                                }
                            }
                            ColumnLayout {
                                Text { text: suiteBackend.uiText("QT_XY_TABLE_Y_AXIS"); color: window.muted; font.pixelSize: window.fs(10) }
                                Text { text: suiteBackend.xyPosY; color: "#f59e0b"; font.family: "Cascadia Mono"; font.pixelSize: window.fs(16) }
                                RowLayout {
                                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_XY_Y_MINUS"); text: "▼"; onClicked: suiteBackend.jogXyTable("y", -1) }
                                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_XY_Y_PLUS"); text: "▲"; onClicked: suiteBackend.jogXyTable("y", 1) }
                                }
                            }
                            Item { Layout.fillWidth: true }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_XY_SAVE"); text: suiteBackend.uiText("BTN_SAVE_CONFIG"); Layout.alignment: Qt.AlignBottom; onClicked: xyTableSaveDialog.open() }
                        }
                    }
                }
            }
            Item { Layout.fillHeight: true }
        }
    }

    // Real decimal-capable SpinBox - QML's own SpinBox works in ints
    // only by default, but the classic panel's QDoubleSpinBox fields
    // here (joint degrees, table mm) are real 2-decimal values -
    // standard Qt Quick fixed-point trick (value stored *100 internally).
    component DecimalSpinBox: SpinBox {
        id: control
        property real realValue: 0
        property real realFrom: 0
        property real realTo: 100
        from: Math.round(realFrom * 100)
        to: Math.round(realTo * 100)
        value: Math.round(realValue * 100)
        stepSize: 100
        editable: true
        signal realValueModified(real value)
        validator: DoubleValidator {
            bottom: Math.min(control.realFrom, control.realTo)
            top: Math.max(control.realFrom, control.realTo)
            decimals: 2
            notation: DoubleValidator.StandardNotation
        }
        textFromValue: function(value, locale) { return Number(value / 100).toLocaleString(locale, "f", 2) }
        valueFromText: function(text, locale) { return Math.round(Number.fromLocaleString(locale, text) * 100) }
        onValueModified: control.realValueModified(control.value / 100)
    }

    Component {
        id: rackGroupComponent
        Card {
            id: rackCard
            required property var modelData
            Layout.preferredWidth: 340
            Layout.preferredHeight: rackColumn.implicitHeight + 28
            ColumnLayout {
                id: rackColumn
                anchors.fill: parent
                anchors.margins: 14
                spacing: 6
                RowLayout {
                    Layout.fillWidth: true
                    Text { text: rackCard.modelData.title; color: window.cyan; font.bold: true; font.pixelSize: window.fs(12); Layout.fillWidth: true }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RK_RESET"); text: suiteBackend.uiText("BTN_RESET_MODULE"); implicitHeight: 26; onClicked: window.requestConfirm(suiteBackend.uiText("BTN_RESET_MODULE"), suiteBackend.uiText("MSG_CONFIRM_RESET_MODULE"), function() { suiteBackend.resetRackSystem() }, suiteBackend.uiText("BTN_RESET_MODULE")) }
                }
                RowLayout {
                    Text { text: suiteBackend.uiText("LBL_RACK_TYPE"); color: window.muted; font.pixelSize: window.fs(10) }
                    ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RK_TYPE");
                        Layout.preferredWidth: 150
                        model: suiteBackend.rackTypeLabels
                        currentIndex: suiteBackend.rackTypeOptions.indexOf(rackCard.modelData.type)
                        onActivated: suiteBackend.setRackType(rackCard.modelData.rackId, suiteBackend.rackTypeOptions[currentIndex])
                    }
                }
                ColumnLayout {
                    visible: rackCard.modelData.active
                    spacing: 6
                    Text { text: suiteBackend.uiText("LBL_RACK_GEOMETRY_NOTE"); color: window.muted; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Repeater {
                        model: ["width", "depth"]
                        RowLayout {
                            required property string modelData
                            Text { text: suiteBackend.uiText("LBL_RACK_" + modelData.toUpperCase()); color: window.muted }
                            SpinBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RK_DIM");
                                from: 40; to: 1000; stepSize: 1; editable: true
                                value: rackCard.modelData[parent.modelData]
                                onValueModified: suiteBackend.setRackDimension(rackCard.modelData.rackId, parent.modelData, value)
                            }
                        }
                    }
                    RowLayout {
                        Text { text: suiteBackend.uiText("LBL_RACK_COLOR"); color: window.muted }
                        Rectangle { width: 24; height: 24; color: rackCard.modelData.color }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RK_COLOR");
                            text: rackCard.modelData.color
                            maximumLength: 7
                            validator: RegularExpressionValidator { regularExpression: /#[0-9a-fA-F]{6}/ }
                            onEditingFinished: if (acceptableInput) suiteBackend.setRackColor(rackCard.modelData.rackId, text)
                        }
                    }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RKPREV"); text: suiteBackend.uiText("LBL_RACK_PREVIEW"); onClicked: suiteBackend.previewRack(rackCard.modelData.rackId) }
                    RowLayout {
                        Layout.fillWidth: true
                        Text { text: suiteBackend.uiText("LBL_CAPACITY"); color: window.muted; font.pixelSize: window.fs(10) }
                        Slider { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RK_CAPACITY");
                            Layout.fillWidth: true
                            from: 1; to: rackCard.modelData.maxCapacity
                            value: rackCard.modelData.capacity
                            onMoved: suiteBackend.setRackCapacity(rackCard.modelData.rackId, Math.round(value))
                        }
                        Text { text: rackCard.modelData.capacity; color: "#38bdf8"; font.family: "Cascadia Mono"; Layout.preferredWidth: 24 }
                    }
                    Text { text: suiteBackend.uiText("LBL_USABLE_SLOTS"); color: window.muted; font.pixelSize: window.fs(10) }
                    GridLayout {
                        columns: 6
                        columnSpacing: 3
                        rowSpacing: 3
                        Repeater {
                            model: rackCard.modelData.slots
                            delegate: Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RK_SLOT");
                                required property bool modelData
                                required property int index
                                implicitWidth: 34
                                implicitHeight: 34
                                checkable: true
                                checked: modelData
                                text: (index + 1) + "\n" + (modelData ? "☑" : "☐")
                                font.pixelSize: window.fs(8)
                                onClicked: suiteBackend.toggleRackSlot(rackCard.modelData.rackId, index)
                            }
                        }
                    }
                    Text { text: suiteBackend.uiText("LBL_BASE_PICKUP_POS"); color: window.muted; font.pixelSize: window.fs(10) }
                    GridLayout {
                        columns: 3
                        columnSpacing: 6
                        rowSpacing: 4
                        Repeater {
                            model: ["j1", "j2", "j3", "j4", "j5", "j6"]
                            delegate: ColumnLayout {
                                required property string modelData
                                spacing: 1
                                Text { text: modelData.toUpperCase() + " (°)"; color: window.muted; font.pixelSize: window.fs(8) }
                                DecimalSpinBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RK_PICKPOS");
                                    realFrom: -360; realTo: 360
                                    realValue: rackCard.modelData.pos[modelData]
                                    Layout.preferredWidth: 100
                                    onRealValueModified: function(v) { suiteBackend.setRackPos(rackCard.modelData.rackId, modelData, v) }
                                }
                            }
                        }
                    }
                    RowLayout {
                        visible: rackCard.modelData.showTable
                        spacing: 12
                        Repeater {
                            model: ["tx", "ty"]
                            delegate: ColumnLayout {
                                required property string modelData
                                spacing: 1
                                Text { text: suiteBackend.uiText("QT_XY_TABLE_LABEL") + " " + modelData.substring(1).toUpperCase() + " (mm)"; color: "#d97706"; font.pixelSize: window.fs(8) }
                                DecimalSpinBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RK_PICKPOS");
                                    realFrom: -5000; realTo: 5000
                                    realValue: rackCard.modelData.pos[modelData]
                                    Layout.preferredWidth: 100
                                    onRealValueModified: function(v) { suiteBackend.setRackPos(rackCard.modelData.rackId, modelData, v) }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    Component {
        id: rackComponent
        ColumnLayout {
            width: contentLoader.width
            spacing: 12
            RowLayout {
                Layout.fillWidth: true
                Text { text: suiteBackend.uiText("HEADING_RACK_MANAGER"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
                Item { Layout.fillWidth: true }
                ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RK_ROBOT");
                    id: rackRobotCombo
                    Layout.preferredWidth: 200
                    model: suiteBackend.rackRobotOptions
                    textRole: "label"
                    valueRole: "id"
                    Component.onCompleted: currentIndex = indexOfValue(suiteBackend.rackSelectedRobotId)
                    Connections {
                        target: suiteBackend
                        function onRackChanged() {
                            var idx = rackRobotCombo.indexOfValue(suiteBackend.rackSelectedRobotId)
                            if (idx !== rackRobotCombo.currentIndex) rackRobotCombo.currentIndex = idx
                        }
                    }
                    onActivated: suiteBackend.selectRackRobot(currentValue)
                }
            }
            ColumnLayout {
                visible: !suiteBackend.rackEnabled
                Layout.alignment: Qt.AlignHCenter
                Layout.topMargin: 40
                spacing: 8
                Text { text: suiteBackend.uiText("LBL_NO_MODULE_ASSIGNED").replace("{machine}", "Rack"); color: window.textPrimary; font.bold: true; Layout.alignment: Qt.AlignHCenter }
                Text { text: suiteBackend.uiText("LBL_NO_MODULE_DESC"); color: window.muted; wrapMode: Text.WordWrap; Layout.preferredWidth: 320; horizontalAlignment: Text.AlignHCenter }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RK_ENABLE"); text: suiteBackend.uiText("BTN_ENABLE_MODULE").replace("{machine}", "Rack"); enabled: suiteBackend.rackHasRobot; onClicked: suiteBackend.enableRackSystem(); Layout.alignment: Qt.AlignHCenter }
            }
            RowLayout {
                visible: suiteBackend.rackEnabled
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RK_REMOVE");
                    id: rackRemoveButton
                    text: suiteBackend.uiText("BTN_REMOVE_MODULE")
                    contentItem: Text { text: rackRemoveButton.text; color: "#f43f5e" }
                    onClicked: window.requestConfirm(suiteBackend.uiText("BTN_REMOVE_MODULE"), suiteBackend.uiText("MSG_CONFIRM_REMOVE_MODULE"), function() { suiteBackend.disableRackSystem() }, suiteBackend.uiText("BTN_REMOVE_MODULE"))
                }
            }
            Flickable {
                visible: suiteBackend.rackEnabled
                Layout.fillWidth: true
                Layout.fillHeight: true
                contentWidth: rackRow.implicitWidth
                contentHeight: rackRow.implicitHeight
                clip: true
                RowLayout {
                    id: rackRow
                    spacing: 12
                    Repeater {
                        model: suiteBackend.rackData
                        delegate: rackGroupComponent
                    }
                }
            }
            Rectangle {
                visible: suiteBackend.rackEnabled
                Layout.fillWidth: true
                Layout.preferredHeight: 260
                color: "#ffffff"
                Component.onCompleted: if (visible) suiteBackend.refreshVacuumPreview()
                onVisibleChanged: if (visible) suiteBackend.refreshVacuumPreview()
                Connections {
                    target: suiteBackend
                    function onRackChanged() { if (suiteBackend.activePanel === "rack") suiteBackend.refreshVacuumPreview() }
                }
                Image {
                    anchors.fill: parent
                    fillMode: Image.PreserveAspectFit
                    cache: false
                    source: suiteBackend.vacuumPreviewVersion > 0 && suiteBackend.vacuumPreviewError === "" ? "image://vacuumFrame/" + suiteBackend.vacuumPreviewVersion : ""
                    MouseArea { hoverEnabled: true; ToolTip.visible: containsMouse; ToolTip.delay: 600; ToolTip.text: suiteBackend.uiText("TIP_UI_3DVIEW");
                        anchors.fill: parent
                        property real lastX: 0
                        property real lastY: 0
                        onPressed: function(mouse) { lastX=mouse.x; lastY=mouse.y }
                        onPositionChanged: function(mouse) {
                            if (pressed) suiteBackend.vacuumPreviewOrbit(mouse.x-lastX, mouse.y-lastY)
                            lastX=mouse.x; lastY=mouse.y
                        }
                        onWheel: function(wheel) { suiteBackend.vacuumPreviewZoom(wheel.angleDelta.y > 0 ? .9 : 1.1) }
                    }
                }
                Text { anchors.centerIn: parent; text: suiteBackend.vacuumPreviewError; color: "#991b1b" }
            }
            Item { Layout.fillHeight: true; visible: !suiteBackend.rackEnabled }
        }
    }

    Component {
        id: overviewComponent
        ColumnLayout {
            width: contentLoader.width
            spacing: 14
            Text { text: suiteBackend.uiText("HEADING_OVERVIEW"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
            RowLayout {
                Layout.fillWidth: true
                spacing: 14
                Card {
                    Layout.preferredWidth: 320
                    Layout.preferredHeight: 150
                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 14
                        spacing: 6
                        Text { text: suiteBackend.uiText("GROUP_ACTIVE_CONTROLLER"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(11) }
                        GridLayout {
                            columns: 2
                            columnSpacing: 12
                            rowSpacing: 4
                            Text { text: suiteBackend.uiText("COMMON_NAME"); color: window.muted; font.pixelSize: window.fs(10) }
                            Text { text: suiteBackend.overviewName; color: window.textPrimary; font.pixelSize: window.fs(10) }
                            Text { text: suiteBackend.uiText("LBL_IP"); color: window.muted; font.pixelSize: window.fs(10) }
                            Text { text: suiteBackend.overviewIp; color: window.textPrimary; font.pixelSize: window.fs(10) }
                            Text { text: suiteBackend.uiText("COMMON_ROBOTS"); color: window.muted; font.pixelSize: window.fs(10) }
                            Text { text: suiteBackend.overviewRobotCount; color: window.textPrimary; font.pixelSize: window.fs(10) }
                            Text { text: suiteBackend.uiText("LBL_ONLINE"); color: window.muted; font.pixelSize: window.fs(10) }
                            Text { text: suiteBackend.overviewOnlineCount; color: window.textPrimary; font.pixelSize: window.fs(10) }
                        }
                    }
                }
                Card {
                    Layout.preferredWidth: 320
                    Layout.preferredHeight: 150
                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 14
                        spacing: 6
                        Text { text: suiteBackend.uiText("GROUP_SYSTEM_METRICS"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(11) }
                        GridLayout {
                            columns: 2
                            columnSpacing: 12
                            rowSpacing: 4
                            Text { text: suiteBackend.uiText("LBL_CPU_LOAD"); color: window.muted; font.pixelSize: window.fs(10) }
                            Text { text: suiteBackend.overviewCpu; color: window.textPrimary; font.pixelSize: window.fs(10) }
                            Text { text: suiteBackend.uiText("COMMON_MEMORY"); color: window.muted; font.pixelSize: window.fs(10) }
                            Text { text: suiteBackend.overviewMem; color: window.textPrimary; font.pixelSize: window.fs(10) }
                            Text { text: suiteBackend.uiText("COMMON_TEMPERATURE"); color: window.muted; font.pixelSize: window.fs(10) }
                            Text { text: suiteBackend.overviewTemp; color: window.textPrimary; font.pixelSize: window.fs(10) }
                            Text { text: suiteBackend.uiText("LBL_UPTIME"); color: window.muted; font.pixelSize: window.fs(10) }
                            Text { text: suiteBackend.overviewUptime; color: window.textPrimary; font.pixelSize: window.fs(10) }
                        }
                    }
                }
                Item { Layout.fillWidth: true }
            }
            Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: window.panelBorder }
            RowLayout {
                Layout.fillWidth: true
                Text { text: suiteBackend.uiText("COMMON_ROBOT"); color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 90 }
                Text { text: suiteBackend.uiText("COL_MODEL"); color: window.muted; font.pixelSize: window.fs(10); Layout.fillWidth: true }
                Text { text: suiteBackend.uiText("COMMON_ROLE"); color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 120 }
                Text { text: suiteBackend.uiText("COL_STATUS"); color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 210 }
                Text { text: suiteBackend.uiText("COL_SPEED_ACCEL"); color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 130 }
            }
            ListView {
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                model: suiteBackend.overviewRobots
                delegate: Rectangle {
                    required property var modelData
                    required property int index
                    width: ListView.view.width
                    height: 28
                    radius: 6
                    color: index % 2 === 0 ? "transparent" : window.panelAlt
                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 4
                        Text { text: "#" + modelData.id; color: window.cyan; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); Layout.preferredWidth: 86 }
                        Text { text: modelData.model; color: window.textPrimary; font.pixelSize: window.fs(10); Layout.fillWidth: true; elide: Text.ElideRight }
                        Text { text: modelData.role; color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 120 }
                        Text { text: modelData.status; color: modelData.motionSource === "live" ? window.green : (modelData.motionSource === "simulated" ? window.amber : window.muted); font.pixelSize: window.fs(10); Layout.preferredWidth: 210; elide: Text.ElideRight }
                        Text { text: modelData.speedAccel; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); Layout.preferredWidth: 130 }
                    }
                }
            }
        }
    }

    // The path of a trajectory on one plane (the points are already fitted to the size of the view by the bridge).
    component PathCanvas: Canvas {
        id: pathCanvas
        property var pts: []
        onPtsChanged: requestPaint()
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onPaint: {
            var ctx = getContext("2d")
            ctx.reset()
            ctx.fillStyle = "#0d1117"
            ctx.fillRect(0, 0, width, height)
            if (!pts || pts.length === 0) return
            ctx.strokeStyle = "#38bdf8"
            ctx.lineWidth = 2
            ctx.beginPath()
            ctx.moveTo(pts[0].x, pts[0].y)
            for (var i = 1; i < pts.length; i++) ctx.lineTo(pts[i].x, pts[i].y)
            ctx.stroke()
            ctx.fillStyle = "#34d399"
            ctx.beginPath(); ctx.arc(pts[0].x, pts[0].y, 4, 0, Math.PI * 2); ctx.fill()
            if (pts.length > 1) {
                ctx.fillStyle = "#fb7185"
                ctx.beginPath(); ctx.arc(pts[pts.length - 1].x, pts[pts.length - 1].y, 4, 0, Math.PI * 2); ctx.fill()
            }
        }
    }

    // The three views of a path, its summary and what is wrong with it.
    component PathViewer: ColumnLayout {
        id: viewer
        property var view: ({})
        spacing: 6
        Flow {
            Layout.fillWidth: true
            spacing: 10
            Repeater {
                model: viewer.view.paths || []
                delegate: ColumnLayout {
                    required property var modelData
                    spacing: 2
                    PathCanvas {
                        objectName: "pathCanvas_" + modelData.plane
                        width: suiteBackend.extras.trajectoryViewWidth
                        height: suiteBackend.extras.trajectoryViewHeight
                        pts: modelData.points
                    }
                    Text { text: modelData.label; color: window.muted; font.pixelSize: window.fs(9); Layout.alignment: Qt.AlignHCenter }
                }
            }
        }
        Text { objectName: "pathSummary"; text: viewer.view.summary || ""; color: window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
        Text { visible: viewer.view.clean === true; text: suiteBackend.uiText("TRJ_CLEAN"); color: window.green; font.bold: true; font.pixelSize: window.fs(11) }
        Repeater {
            model: viewer.view.issues || []
            delegate: Text { required property var modelData; text: modelData; color: window.amber; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
        }
    }

    // Asked before Play or Send when the check of the trajectory is switched on.
    Dialog {
        id: previewDialog
        objectName: "previewDialog"
        anchors.centerIn: Overlay.overlay
        modal: true
        width: 760
        title: suiteBackend.uiText("TRJ_PREVIEW_TITLE")
        background: Rectangle { color: window.panel; radius: 16; border.width: 1; border.color: window.panelBorder }
        contentItem: ColumnLayout {
            spacing: 8
            Text {
                text: suiteBackend.extras.pendingPreview.clean === true ? suiteBackend.uiText("TRJ_ASK_CLEAN") : suiteBackend.uiText("TRJ_ASK_ISSUES").replace("{count}", suiteBackend.extras.pendingPreview.count)
                color: window.textPrimary
                font.pixelSize: window.fs(12)
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
            }
            PathViewer { Layout.fillWidth: true; view: suiteBackend.extras.pendingPreview }
        }
        footer: DialogButtonBox {
            background: Rectangle { color: "transparent" }
            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CD_OK");
                objectName: "previewConfirm"
                text: suiteBackend.extras.pendingKind === "send" ? suiteBackend.uiText("TRJ_SEND") : (suiteBackend.extras.pendingPreview.clean === true ? suiteBackend.uiText("TRJ_PLAY") : suiteBackend.uiText("TRJ_PLAY_ANYWAY"))
                DialogButtonBox.buttonRole: DialogButtonBox.AcceptRole
            }
            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MT_NO");
                objectName: "previewCancel"
                text: suiteBackend.uiText("COMMON_CANCEL")
                DialogButtonBox.buttonRole: DialogButtonBox.RejectRole
            }
        }
        onAccepted: suiteBackend.extras.confirmPreview()
        onRejected: suiteBackend.extras.cancelPreview()
    }
    Connections {
        target: suiteBackend.extras
        function onPreviewRequested() { previewDialog.open() }
    }

    Component {
        id: swarmComponent
        ColumnLayout {
            width: contentLoader.width
            height: contentLoader.height
            spacing: 10
            RowLayout {
                Layout.fillWidth: true
                Text { text: suiteBackend.uiText("HEADING_SWARM"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
                Item { Layout.fillWidth: true }
                CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SWARM");
                    objectName: "swarmSwitch"
                    text: suiteBackend.uiText("SWARM_SWITCH")
                    palette.windowText: window.textPrimary
                    checked: suiteBackend.extras.swarmEnabled
                    onToggled: suiteBackend.extras.setSwarmEnabled(checked)
                }
            }
            Text { visible: !suiteBackend.extras.swarmEnabled; text: suiteBackend.uiText("SWARM_SWITCH_HINT"); color: window.muted; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
            ColumnLayout {
                visible: suiteBackend.extras.swarmEnabled
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 8
                Text { objectName: "swarmSummary"; text: suiteBackend.extras.swarmSummary; color: window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8
                    ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SWFILTER");
                        id: swarmFilterCombo
                        objectName: "swarmFilter"
                        Layout.preferredWidth: 200
                        model: suiteBackend.extras.swarmFilters
                        textRole: "label"
                        valueRole: "value"
                        currentIndex: Math.max(0, indexOfValue(suiteBackend.extras.swarmFilter))
                        onActivated: suiteBackend.extras.setSwarmFilter(currentValue)
                    }
                    TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SWSEARCH");
                        objectName: "swarmSearch"
                        Layout.preferredWidth: 220
                        placeholderText: suiteBackend.uiText("SWARM_SEARCH")
                        color: window.textPrimary
                        text: suiteBackend.extras.swarmText
                        onTextEdited: suiteBackend.extras.setSwarmText(text)
                        background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                    }
                    Item { Layout.fillWidth: true }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SWSTOPALL"); objectName: "swarmStopAll"; text: suiteBackend.uiText("SWARM_STOP_ALL"); onClicked: suiteBackend.extras.swarmStopAll() }
                }
                RowLayout {
                    Layout.fillWidth: true
                    Text { text: suiteBackend.uiText("SWARM_COL_SERVER"); color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 150 }
                    Text { text: suiteBackend.uiText("COMMON_ROBOT"); color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 130 }
                    Text { text: suiteBackend.uiText("SWARM_COL_MODEL"); color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 150 }
                    Text { text: suiteBackend.uiText("SWARM_COL_SOURCE"); color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 110 }
                    Text { text: suiteBackend.uiText("SWARM_COL_PLAYBACK"); color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 90 }
                    Text { text: suiteBackend.uiText("SWARM_COL_HOLDER"); color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 110 }
                    Text { text: suiteBackend.uiText("SWARM_COL_COMBINED"); color: window.muted; font.pixelSize: window.fs(10); Layout.fillWidth: true }
                }
                ListView {
                    objectName: "swarmList"
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    spacing: 2
                    model: suiteBackend.extras.swarmRows
                    delegate: Rectangle {
                        required property var modelData
                        required property int index
                        width: ListView.view.width
                        height: 30
                        radius: 6
                        color: modelData.attention ? "#2a1d12" : (index % 2 === 0 ? "transparent" : window.panelAlt)
                        border.width: modelData.active ? 1 : 0
                        border.color: window.cyan
                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 4
                            spacing: 0
                            Text { text: modelData.server; color: window.textPrimary; font.pixelSize: window.fs(10); Layout.preferredWidth: 150; elide: Text.ElideRight }
                            Text { text: modelData.down ? "" : modelData.robot; color: window.cyan; font.pixelSize: window.fs(10); Layout.preferredWidth: 130; elide: Text.ElideRight }
                            Text { text: modelData.model; color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 150; elide: Text.ElideRight }
                            Text { text: modelData.sourceText; color: modelData.source === "live" ? window.green : (modelData.source === "simulated" ? window.amber : window.muted); font.pixelSize: window.fs(10); Layout.preferredWidth: 110; elide: Text.ElideRight }
                            Text { text: modelData.playbackText; color: window.textPrimary; font.pixelSize: window.fs(10); Layout.preferredWidth: 90 }
                            Text { text: modelData.holder; color: window.amber; font.pixelSize: window.fs(10); Layout.preferredWidth: 110; elide: Text.ElideRight }
                            Text { text: modelData.combinedText; color: window.muted; font.pixelSize: window.fs(10); Layout.fillWidth: true; elide: Text.ElideRight }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_NV_ROBOT"); visible: !modelData.down; text: suiteBackend.uiText("SWARM_OPEN"); onClicked: suiteBackend.extras.swarmOpen(modelData.connId, modelData.robotId) }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SWSTOPSRV"); text: suiteBackend.uiText("SWARM_STOP_SERVER"); onClicked: suiteBackend.extras.swarmStopServer(modelData.connId) }
                        }
                    }
                }
                Text { visible: suiteBackend.extras.swarmRows.length === 0; text: suiteBackend.uiText("SWARM_NO_ROWS"); color: window.muted; font.pixelSize: window.fs(11) }
            }
        }
    }

    Component {
        id: updatesComponent
        Flickable {
            id: updatesRoot
            width: contentLoader.width
            height: contentLoader.height
            contentWidth: width
            contentHeight: updatesColumn.implicitHeight + 12
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            property var su: suiteBackend.selfUpdateView
            property var fu: suiteBackend.fleetUpdateView
            property var ub: suiteBackend.updateBundleView
            property var au: suiteBackend.appUpdatesView
            property var mt: suiteBackend.maintenanceView
            property var mf: suiteBackend.manifestFlashView
            property var op: suiteBackend.operatorPinView
            property var sw: suiteBackend.updateSwitchesView
            function markColour(mark) {
                if (mark === "done") return "#4fd08a"
                if (mark === "now") return window.cyan
                if (mark === "failed") return "#ee6b80"
                return "#556070"
            }
            ColumnLayout {
                id: updatesColumn
                width: updatesRoot.width - 14
                spacing: 10
                RowLayout {
                    Layout.fillWidth: true
                    Text { text: suiteBackend.uiText("HEADING_UPDATES"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
                    Item { Layout.fillWidth: true }
                    CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_UPDATES");
                        objectName: "updatesSwitch"
                        text: suiteBackend.uiText("UPD_SWITCH")
                        palette.windowText: window.textPrimary
                        checked: suiteBackend.extras.updatesEnabled
                        onToggled: suiteBackend.extras.setUpdatesEnabled(checked)
                    }
                }
                Text { text: suiteBackend.extras.updatesEnabled ? suiteBackend.uiText("UPD_DISCLAIMER") : suiteBackend.uiText("UPD_SWITCH_HINT"); color: window.muted; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SU_NOTICE_PREF");
                    objectName: "updateNoticeSwitch"
                    text: suiteBackend.uiText("UPD_NOTICE_SWITCH")
                    palette.windowText: window.textPrimary
                    checked: suiteBackend.extras.updateNoticeEnabled
                    onToggled: suiteBackend.extras.setUpdateNoticeEnabled(checked)
                }
                Text { text: suiteBackend.uiText("UPD_NOTICE_HINT"); color: window.muted; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SU_CHECK");
                    objectName: "updatesCheck"
                    visible: suiteBackend.extras.updatesEnabled
                    enabled: !suiteBackend.extras.updateBusy
                    text: suiteBackend.extras.updateBusy ? suiteBackend.uiText("UPD_CHECKING") : suiteBackend.uiText("UPD_CHECK")
                    onClicked: suiteBackend.extras.checkUpdates()
                }
                Repeater {
                    model: suiteBackend.extras.updateResult.rows || []
                    delegate: Card {
                        required property var modelData
                        Layout.fillWidth: true
                        Layout.preferredHeight: 74
                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 10
                            spacing: 3
                            Text { text: modelData.title; color: modelData.bad ? window.amber : window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                            Text { text: suiteBackend.uiText("UPD_INSTALLED") + ": " + modelData.installed + "    " + suiteBackend.uiText("UPD_LATEST") + ": " + modelData.latest + "    " + modelData.state; color: window.textPrimary; font.pixelSize: window.fs(11) }
                            Text { visible: modelData.api !== ""; text: modelData.api; color: modelData.bad ? window.amber : window.muted; font.pixelSize: window.fs(10) }
                        }
                    }
                }
                Repeater {
                    model: suiteBackend.extras.updateResult.errors || []
                    delegate: Text { required property var modelData; text: modelData; color: window.amber; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                }

                // -- The switches of the server that decide whether updating is possible and what is asked first. Not shown by a server that does not carry them. --
                ColumnLayout {
                    objectName: "updateSwitchesCard"
                    visible: updatesRoot.sw.loaded === true
                    Layout.fillWidth: true
                    Layout.topMargin: 6
                    spacing: 6
                    Text { objectName: "updateSwitchesTitle"; text: updatesRoot.sw.title || ""; color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(14); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Text { text: updatesRoot.sw.intro || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Repeater {
                        model: updatesRoot.sw.switches || []
                        delegate: ColumnLayout {
                            required property var modelData
                            Layout.fillWidth: true
                            spacing: 2
                            CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_USW_SWITCH");
                                objectName: "updateSwitch_" + modelData.key
                                text: modelData.title
                                palette.windowText: window.textPrimary
                                checked: modelData.on === true
                                onToggled: suiteBackend.setUpdateSwitch(modelData.key, checked)
                            }
                            Text { text: modelData.hint; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        }
                    }
                    RowLayout {
                        spacing: 8
                        Text { text: updatesRoot.sw.secondsLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_US_SECS");
                            objectName: "updateSwitchSeconds"
                            text: updatesRoot.sw.seconds || ""
                            maximumLength: 4
                            inputMethodHints: Qt.ImhDigitsOnly
                            Layout.preferredWidth: 90
                            onTextEdited: suiteBackend.setUpdateSwitchSeconds(text)
                        }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_US_SECS_APPLY"); objectName: "updateSwitchSecondsSave"; text: updatesRoot.sw.saveLabel || ""; enabled: updatesRoot.sw.canSaveSeconds === true; onClicked: suiteBackend.saveUpdateSwitchSeconds() }
                        Text { text: updatesRoot.sw.secondsRange || ""; color: "#556070"; font.pixelSize: window.fs(10) }
                    }
                    Rectangle {
                        objectName: "updateSwitchConfirm"
                        visible: (updatesRoot.sw.confirm || "") !== ""
                        Layout.fillWidth: true
                        Layout.preferredHeight: updateSwitchConfirmColumn.implicitHeight + 20
                        color: "transparent"
                        border.width: 1
                        border.color: window.amber
                        ColumnLayout {
                            id: updateSwitchConfirmColumn
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.top: parent.top
                            anchors.margins: 10
                            spacing: 6
                            Text { text: updatesRoot.sw.confirmTitle || ""; color: window.amber; font.bold: true; font.pixelSize: window.fs(12) }
                            Text { objectName: "updateSwitchConfirmText"; text: updatesRoot.sw.confirm || ""; color: window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            RowLayout {
                                spacing: 8
                                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_OP_YES"); objectName: "updateSwitchConfirmYes"; text: updatesRoot.sw.confirmYes || ""; onClicked: suiteBackend.confirmUpdateSwitch() }
                                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MT_NO"); objectName: "updateSwitchConfirmNo"; text: updatesRoot.sw.confirmNo || ""; onClicked: suiteBackend.cancelUpdateSwitch() }
                            }
                        }
                    }
                    Text { objectName: "updateSwitchMessage"; visible: (updatesRoot.sw.message || "") !== ""; text: updatesRoot.sw.message || ""; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                }

                // -- The programs of the machine against their newest signed release. It only looks until the switch is turned on (off by default). --
                Rectangle { Layout.fillWidth: true; Layout.topMargin: 6; Layout.preferredHeight: 1; color: window.panelBorder }
                RowLayout {
                    Layout.fillWidth: true
                    Text { objectName: "selfUpdateTitle"; text: updatesRoot.su.title || ""; color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(14); Layout.fillWidth: true; wrapMode: Text.WordWrap }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SU_CHECK");
                        objectName: "selfUpdateCheck"
                        text: updatesRoot.su.checkLabel || ""
                        enabled: updatesRoot.su.canCheck === true
                        onClicked: suiteBackend.refreshSelfUpdate()
                    }
                }
                Text { text: updatesRoot.su.intro || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SU_APPLY_PREF");
                    objectName: "selfUpdateSwitch"
                    text: updatesRoot.su.switchText || ""
                    palette.windowText: window.textPrimary
                    checked: updatesRoot.su.applyOn === true
                    onToggled: suiteBackend.setSelfUpdateApply(checked)
                }
                Text { text: updatesRoot.su.switchHint || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "selfUpdateFailure"; visible: (updatesRoot.su.failure || "") !== ""; text: updatesRoot.su.failure || ""; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Repeater {
                    model: updatesRoot.su.rows || []
                    delegate: Card {
                        required property var modelData
                        objectName: "selfUpdateRow_" + modelData.id
                        Layout.fillWidth: true
                        Layout.preferredHeight: selfUpdateRowColumn.implicitHeight + 20
                        ColumnLayout {
                            id: selfUpdateRowColumn
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.top: parent.top
                            anchors.margins: 10
                            spacing: 4
                            RowLayout {
                                Layout.fillWidth: true
                                Text { text: modelData.title; color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                                Text { text: modelData.repo; color: "#556070"; font.family: "Cascadia Mono"; font.pixelSize: window.fs(9); Layout.fillWidth: true; elide: Text.ElideRight }
                                Text { objectName: "selfUpdateState_" + modelData.id; text: modelData.stateLabel; color: modelData.state === "behind" ? window.amber : modelData.state === "current" ? "#4fd08a" : "#7f8ea1"; font.pixelSize: window.fs(11) }
                            }
                            Text {
                                text: (updatesRoot.su.columns[1] || "") + ": " + modelData.installed + "    " + (updatesRoot.su.columns[2] || "") + ": " + modelData.previous + "    " + (updatesRoot.su.columns[3] || "") + ": " + modelData.latest
                                color: window.textPrimary; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true
                            }
                            Text { visible: modelData.note !== ""; text: modelData.note; color: window.amber; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            RowLayout {
                                spacing: 8
                                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SU_UPDATE"); objectName: "selfUpdateApply_" + modelData.id; text: updatesRoot.su.updateLabel || ""; enabled: modelData.canUpdate === true; onClicked: suiteBackend.requestSelfUpdate("apply", modelData.id) }
                                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MT_ROLLBACK"); objectName: "selfUpdateRollback_" + modelData.id; text: updatesRoot.su.goBackLabel || ""; enabled: modelData.canGoBack === true; onClicked: suiteBackend.requestSelfUpdate("rollback", modelData.id) }
                            }
                        }
                    }
                }
                Text { objectName: "selfUpdateMode"; visible: (updatesRoot.su.mode || "") !== ""; text: updatesRoot.su.mode || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Card {
                    objectName: "selfUpdateConfirm"
                    visible: (updatesRoot.su.confirm || "") !== ""
                    Layout.fillWidth: true
                    Layout.preferredHeight: selfUpdateConfirmColumn.implicitHeight + 20
                    border.color: window.amber
                    ColumnLayout {
                        id: selfUpdateConfirmColumn
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.top: parent.top
                        anchors.margins: 10
                        spacing: 6
                        Text { text: updatesRoot.su.confirmTitle || ""; color: window.amber; font.bold: true; font.pixelSize: window.fs(12) }
                        Text { objectName: "selfUpdateConfirmText"; text: updatesRoot.su.confirm || ""; color: window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { text: updatesRoot.su.confirmNote || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: updatesRoot.su.needsPassword === true || updatesRoot.su.needsAccountCode === true; text: updatesRoot.su.proofHint || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: updatesRoot.su.needsPassword === true; text: updatesRoot.su.passwordLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MYPASS2");
                            id: suProofPassword
                            objectName: "suProofPassword"
                            visible: updatesRoot.su.needsPassword === true
                            echoMode: pwEyeSu.revealed ? TextInput.Normal : TextInput.Password
                            rightPadding: 44
                            EyeButton { id: pwEyeSu }
                            Layout.preferredWidth: 240
                        }
                        Text { visible: updatesRoot.su.needsAccountCode === true; text: updatesRoot.su.accountCodeLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TP_CODE");
                            id: suProofCode
                            objectName: "suProofCode"
                            visible: updatesRoot.su.needsAccountCode === true
                            maximumLength: 20
                            Layout.preferredWidth: 200
                        }
                        RowLayout {
                            spacing: 8
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SU_YES");
                                objectName: "selfUpdateConfirmYes"
                                text: updatesRoot.su.confirmYes || ""
                                enabled: (updatesRoot.su.needsPassword !== true || suProofPassword.text.length > 0) && (updatesRoot.su.needsAccountCode !== true || suProofCode.text.trim().length >= 6)
                                onClicked: { suiteBackend.confirmSelfUpdateWithProof(suProofPassword.text, suProofCode.text); suProofPassword.clear(); suProofCode.clear() }
                            }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MT_NO"); objectName: "selfUpdateConfirmNo"; text: updatesRoot.su.confirmNo || ""; onClicked: { suProofPassword.clear(); suProofCode.clear(); suiteBackend.cancelSelfUpdate() } }
                        }
                    }
                }
                Text { objectName: "selfUpdateMessage"; visible: (updatesRoot.su.message || "") !== ""; text: updatesRoot.su.message || ""; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Card {
                    objectName: "selfUpdateJob"
                    visible: (updatesRoot.su.job.title || "") !== ""
                    Layout.fillWidth: true
                    Layout.preferredHeight: selfUpdateJobColumn.implicitHeight + 20
                    ColumnLayout {
                        id: selfUpdateJobColumn
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.top: parent.top
                        anchors.margins: 10
                        spacing: 6
                        RowLayout {
                            Layout.fillWidth: true
                            Text { text: updatesRoot.su.job.title || ""; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(12) }
                            Text { text: updatesRoot.su.job.versions || ""; color: "#556070"; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10) }
                        }
                        Flow {
                            Layout.fillWidth: true
                            spacing: 6
                            Repeater {
                                model: updatesRoot.su.job.steps || []
                                delegate: Rectangle {
                                    required property var modelData
                                    objectName: "selfUpdateStep_" + modelData.step
                                    property string mark: modelData.mark
                                    implicitWidth: stepText.implicitWidth + 16
                                    implicitHeight: stepText.implicitHeight + 8
                                    radius: 6
                                    color: "transparent"
                                    border.width: 1
                                    border.color: updatesRoot.markColour(modelData.mark)
                                    Text { id: stepText; anchors.centerIn: parent; text: modelData.label; color: updatesRoot.markColour(modelData.mark); font.pixelSize: window.fs(10) }
                                }
                            }
                        }
                        Text { objectName: "selfUpdateDone"; visible: (updatesRoot.su.job.done || "") !== ""; text: updatesRoot.su.job.done || ""; color: "#4fd08a"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { objectName: "selfUpdateFailed"; visible: (updatesRoot.su.job.failed || "") !== ""; text: updatesRoot.su.job.failed || ""; color: "#ee6b80"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: (updatesRoot.su.job.detail || "") !== ""; text: updatesRoot.su.job.detail || ""; color: "#7f8ea1"; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); wrapMode: Text.WrapAnywhere; Layout.fillWidth: true }
                        Text { objectName: "selfUpdateWaiting"; visible: (updatesRoot.su.job.waiting || "") !== ""; text: updatesRoot.su.job.waiting || ""; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        RowLayout {
                            visible: (updatesRoot.su.job.gaveUp || "") !== ""
                            Layout.fillWidth: true
                            spacing: 8
                            Text { objectName: "selfUpdateGaveUp"; text: updatesRoot.su.job.gaveUp || ""; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SU_LOOK"); objectName: "selfUpdateLookAgain"; text: updatesRoot.su.job.lookAgain || ""; onClicked: suiteBackend.lookAgainSelfUpdate() }
                        }
                        Text { visible: (updatesRoot.su.job.log || "") !== ""; text: updatesRoot.su.job.log || ""; color: "#556070"; font.family: "Cascadia Mono"; font.pixelSize: window.fs(9); wrapMode: Text.WrapAnywhere; Layout.fillWidth: true }
                    }
                }

                // -- Versions and maintenance of the installed programs (/api/admin/maintenance). The same switch as above: it only looks until it is turned on (off by default). --
                Rectangle { Layout.fillWidth: true; Layout.topMargin: 6; Layout.preferredHeight: 1; color: window.panelBorder }
                RowLayout {
                    Layout.fillWidth: true
                    Text { objectName: "maintTitle"; text: updatesRoot.mt.title || ""; color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(14); Layout.fillWidth: true; wrapMode: Text.WordWrap }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MT_REFRESH");
                        objectName: "maintRefresh"
                        text: updatesRoot.mt.refreshLabel || ""
                        enabled: updatesRoot.mt.canRefresh === true
                        onClicked: suiteBackend.refreshMaintenance()
                    }
                }
                Text { text: updatesRoot.mt.intro || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "maintFailure"; visible: (updatesRoot.mt.failure || "") !== ""; text: updatesRoot.mt.failure || ""; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "maintEmpty"; visible: (updatesRoot.mt.empty || "") !== ""; text: updatesRoot.mt.empty || ""; color: "#7f8ea1"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Repeater {
                    model: updatesRoot.mt.rows || []
                    delegate: Card {
                        required property var modelData
                        objectName: "maintRow_" + modelData.name
                        Layout.fillWidth: true
                        Layout.preferredHeight: maintRowColumn.implicitHeight + 20
                        ColumnLayout {
                            id: maintRowColumn
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.top: parent.top
                            anchors.margins: 10
                            spacing: 4
                            Text { text: modelData.name; color: window.cyan; font.bold: true; font.family: "Cascadia Mono"; font.pixelSize: window.fs(12) }
                            Text {
                                text: (updatesRoot.mt.columns[1] || "") + ": " + modelData.current + "    " + (updatesRoot.mt.columns[2] || "") + ": " + modelData.previous
                                color: window.textPrimary; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true
                            }
                            Text { text: (updatesRoot.mt.columns[3] || "") + ": " + modelData.last + (modelData.reason !== "" ? " (" + modelData.reason + ")" : ""); color: "#7f8ea1"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            RowLayout {
                                spacing: 8
                                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MT_ROLLBACK"); objectName: "maintRollback_" + modelData.name; text: updatesRoot.mt.rollbackLabel || ""; enabled: modelData.canGoBack === true; onClicked: suiteBackend.requestMaintenance("rollback", modelData.name) }
                                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MT_PRUNE"); objectName: "maintPrune_" + modelData.name; text: updatesRoot.mt.pruneLabel || ""; enabled: modelData.canClean === true; onClicked: suiteBackend.requestMaintenance("prune", modelData.name) }
                            }
                        }
                    }
                }
                Text { objectName: "maintMode"; visible: updatesRoot.mt.loaded === true; text: updatesRoot.mt.mode || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                ColumnLayout {
                    visible: updatesRoot.mt.loaded === true
                    Layout.fillWidth: true
                    spacing: 6
                    RowLayout {
                        spacing: 8
                        Text { text: updatesRoot.mt.keepLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MT_KEEP");
                            objectName: "maintKeep"
                            text: updatesRoot.mt.keep || ""
                            maximumLength: 3
                            inputMethodHints: Qt.ImhDigitsOnly
                            Layout.preferredWidth: 70
                            onTextEdited: suiteBackend.setMaintenanceKeep(text)
                        }
                        Text { text: updatesRoot.mt.keepHint || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    }
                    Text { text: updatesRoot.mt.installTitle || ""; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(12) }
                    Text { text: updatesRoot.mt.installHint || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    RowLayout {
                        spacing: 8
                        Text { text: updatesRoot.mt.packageLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MT_PACKAGE");
                            objectName: "maintPackage"
                            text: updatesRoot.mt.package || ""
                            placeholderText: updatesRoot.mt.packagePlaceholder || ""
                            maximumLength: 128
                            Layout.preferredWidth: 300
                            onTextEdited: suiteBackend.setMaintenancePackage(text)
                        }
                    }
                    CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MT_DOWNGRADE");
                        objectName: "maintDowngrade"
                        text: updatesRoot.mt.allowDowngradeLabel || ""
                        palette.windowText: window.textPrimary
                        checked: updatesRoot.mt.allowDowngrade === true
                        onToggled: suiteBackend.setMaintenanceDowngrade(checked)
                    }
                    Text { objectName: "maintPackageInvalid"; visible: (updatesRoot.mt.packageInvalid || "") !== ""; text: updatesRoot.mt.packageInvalid || ""; color: window.amber; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MT_INSTALL"); objectName: "maintInstall"; text: updatesRoot.mt.installLabel || ""; enabled: updatesRoot.mt.canInstall === true; onClicked: suiteBackend.requestMaintenance("install", (updatesRoot.mt.package || "")) }
                }
                Card {
                    objectName: "maintConfirm"
                    visible: (updatesRoot.mt.confirm || "") !== ""
                    Layout.fillWidth: true
                    Layout.preferredHeight: maintConfirmColumn.implicitHeight + 20
                    border.color: window.amber
                    ColumnLayout {
                        id: maintConfirmColumn
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.top: parent.top
                        anchors.margins: 10
                        spacing: 6
                        Text { text: updatesRoot.mt.confirmTitle || ""; color: window.amber; font.bold: true; font.pixelSize: window.fs(12) }
                        Text { objectName: "maintConfirmText"; text: updatesRoot.mt.confirm || ""; color: window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { text: updatesRoot.mt.confirmNote || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: updatesRoot.mt.needsPassword === true || updatesRoot.mt.needsAccountCode === true; text: updatesRoot.mt.proofHint || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: updatesRoot.mt.needsPassword === true; text: updatesRoot.mt.passwordLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MYPASS2");
                            id: mtProofPassword
                            objectName: "mtProofPassword"
                            visible: updatesRoot.mt.needsPassword === true
                            echoMode: pwEyeMt.revealed ? TextInput.Normal : TextInput.Password
                            rightPadding: 44
                            EyeButton { id: pwEyeMt }
                            Layout.preferredWidth: 240
                        }
                        Text { visible: updatesRoot.mt.needsAccountCode === true; text: updatesRoot.mt.accountCodeLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TP_CODE");
                            id: mtProofCode
                            objectName: "mtProofCode"
                            visible: updatesRoot.mt.needsAccountCode === true
                            maximumLength: 20
                            Layout.preferredWidth: 200
                        }
                        RowLayout {
                            spacing: 8
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MT_YES");
                                objectName: "maintConfirmYes"
                                text: updatesRoot.mt.confirmYes || ""
                                enabled: (updatesRoot.mt.needsPassword !== true || mtProofPassword.text.length > 0) && (updatesRoot.mt.needsAccountCode !== true || mtProofCode.text.trim().length >= 6)
                                onClicked: { suiteBackend.confirmMaintenanceWithProof(mtProofPassword.text, mtProofCode.text); mtProofPassword.clear(); mtProofCode.clear() }
                            }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MT_NO"); objectName: "maintConfirmNo"; text: updatesRoot.mt.confirmNo || ""; onClicked: { mtProofPassword.clear(); mtProofCode.clear(); suiteBackend.cancelMaintenance() } }
                        }
                    }
                }
                Text { objectName: "maintRunning"; visible: (updatesRoot.mt.running || "") !== ""; text: updatesRoot.mt.running || ""; color: "#7f8ea1"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "maintMessage"; visible: (updatesRoot.mt.message || "") !== ""; text: updatesRoot.mt.message || ""; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "maintDone"; visible: (updatesRoot.mt.done || "") !== ""; text: updatesRoot.mt.done || ""; color: "#4fd08a"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }

                // -- The switch of the flash with a signed update manifest (updateManifest.flashEnabled): off by default, turning it on asks first. Only an administrator, and only on a server that carries it. --
                Rectangle { visible: updatesRoot.mf.loaded === true; Layout.fillWidth: true; Layout.topMargin: 6; Layout.preferredHeight: 1; color: window.panelBorder }
                Text { objectName: "mflashTitle"; visible: updatesRoot.mf.loaded === true; text: updatesRoot.mf.title || ""; color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(14); Layout.fillWidth: true; wrapMode: Text.WordWrap }
                Text { visible: updatesRoot.mf.loaded === true; text: updatesRoot.mf.intro || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                ColumnLayout {
                    visible: updatesRoot.mf.loaded === true
                    Layout.fillWidth: true
                    spacing: 2
                    CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MF_SWITCH");
                        objectName: "mflashToggle"
                        text: updatesRoot.mf.toggleTitle || ""
                        palette.windowText: window.textPrimary
                        enabled: updatesRoot.mf.canToggle === true
                        checked: updatesRoot.mf.enabled === true
                        onToggled: suiteBackend.setManifestFlash(checked)
                    }
                    Text { text: updatesRoot.mf.toggleHint || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Text { objectName: "mflashStatus"; text: updatesRoot.mf.status || ""; color: "#7f8ea1"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Text { objectName: "mflashLocked"; visible: (updatesRoot.mf.locked || "") !== ""; text: updatesRoot.mf.locked || ""; color: window.amber; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Text { objectName: "mflashNoKeys"; visible: (updatesRoot.mf.noKeys || "") !== ""; text: updatesRoot.mf.noKeys || ""; color: window.amber; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                }
                Card {
                    objectName: "mflashConfirm"
                    visible: (updatesRoot.mf.confirm || "") !== ""
                    Layout.fillWidth: true
                    Layout.preferredHeight: mflashConfirmColumn.implicitHeight + 20
                    border.color: window.amber
                    ColumnLayout {
                        id: mflashConfirmColumn
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.top: parent.top
                        anchors.margins: 10
                        spacing: 6
                        Text { text: updatesRoot.mf.confirmTitle || ""; color: window.amber; font.bold: true; font.pixelSize: window.fs(12) }
                        Text { objectName: "mflashConfirmText"; text: updatesRoot.mf.confirm || ""; color: window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: updatesRoot.mf.needsPassword === true || updatesRoot.mf.needsAccountCode === true; text: updatesRoot.mf.proofHint || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: updatesRoot.mf.needsPassword === true; text: updatesRoot.mf.passwordLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MYPASS2");
                            id: mfProofPassword
                            objectName: "mfProofPassword"
                            visible: updatesRoot.mf.needsPassword === true
                            echoMode: pwEyeMf.revealed ? TextInput.Normal : TextInput.Password
                            rightPadding: 44
                            EyeButton { id: pwEyeMf }
                            Layout.preferredWidth: 240
                        }
                        Text { visible: updatesRoot.mf.needsAccountCode === true; text: updatesRoot.mf.accountCodeLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TP_CODE");
                            id: mfProofCode
                            objectName: "mfProofCode"
                            visible: updatesRoot.mf.needsAccountCode === true
                            maximumLength: 20
                            Layout.preferredWidth: 200
                        }
                        RowLayout {
                            spacing: 8
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_OP_YES");
                                objectName: "mflashConfirmYes"
                                text: updatesRoot.mf.confirmYes || ""
                                enabled: (updatesRoot.mf.needsPassword !== true || mfProofPassword.text.length > 0) && (updatesRoot.mf.needsAccountCode !== true || mfProofCode.text.trim().length >= 6)
                                onClicked: { suiteBackend.confirmManifestFlashWithProof(mfProofPassword.text, mfProofCode.text); mfProofPassword.clear(); mfProofCode.clear() }
                            }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MT_NO"); objectName: "mflashConfirmNo"; text: updatesRoot.mf.confirmNo || ""; onClicked: { mfProofPassword.clear(); mfProofCode.clear(); suiteBackend.cancelManifestFlash() } }
                        }
                    }
                }
                Text { objectName: "mflashMessage"; visible: (updatesRoot.mf.message || "") !== ""; text: updatesRoot.mf.message || ""; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "mflashDone"; visible: (updatesRoot.mf.done || "") !== ""; text: updatesRoot.mf.done || ""; color: "#4fd08a"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }

                // -- The order that makes the display forget its operator PIN: the switch of the server (off by default, turning it on asks first) and, once it is on, the order (it always asks for the password and a one-time code). Only an administrator, and only on a server that carries it. --
                Rectangle { visible: updatesRoot.op.loaded === true; Layout.fillWidth: true; Layout.topMargin: 6; Layout.preferredHeight: 1; color: window.panelBorder }
                Text { objectName: "opinTitle"; visible: updatesRoot.op.loaded === true; text: updatesRoot.op.title || ""; color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(14); Layout.fillWidth: true; wrapMode: Text.WordWrap }
                Text { visible: updatesRoot.op.loaded === true; text: updatesRoot.op.intro || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                ColumnLayout {
                    visible: updatesRoot.op.loaded === true
                    Layout.fillWidth: true
                    spacing: 2
                    CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_OP_SWITCH");
                        objectName: "opinToggle"
                        text: updatesRoot.op.toggleTitle || ""
                        palette.windowText: window.textPrimary
                        enabled: updatesRoot.op.canToggle === true
                        checked: updatesRoot.op.enabled === true
                        onToggled: suiteBackend.setOperatorPin(checked)
                    }
                    Text { text: updatesRoot.op.toggleHint || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Text { objectName: "opinStatus"; text: updatesRoot.op.status || ""; color: "#7f8ea1"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Text { objectName: "opinLocked"; visible: (updatesRoot.op.locked || "") !== ""; text: updatesRoot.op.locked || ""; color: window.amber; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Text { objectName: "opinNoKey"; visible: (updatesRoot.op.noKey || "") !== ""; text: updatesRoot.op.noKey || ""; color: window.amber; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                }
                Card {
                    objectName: "opinConfirm"
                    visible: (updatesRoot.op.confirm || "") !== ""
                    Layout.fillWidth: true
                    Layout.preferredHeight: opinConfirmColumn.implicitHeight + 20
                    border.color: window.amber
                    ColumnLayout {
                        id: opinConfirmColumn
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.top: parent.top
                        anchors.margins: 10
                        spacing: 6
                        Text { text: updatesRoot.op.confirmTitle || ""; color: window.amber; font.bold: true; font.pixelSize: window.fs(12) }
                        Text { objectName: "opinConfirmText"; text: updatesRoot.op.confirm || ""; color: window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: updatesRoot.op.needsPassword === true || updatesRoot.op.needsAccountCode === true; text: updatesRoot.op.proofHint || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: updatesRoot.op.needsPassword === true; text: updatesRoot.op.passwordLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MYPASS2");
                            id: opProofPassword
                            objectName: "opProofPassword"
                            visible: updatesRoot.op.needsPassword === true
                            echoMode: pwEyeOp.revealed ? TextInput.Normal : TextInput.Password
                            rightPadding: 44
                            EyeButton { id: pwEyeOp }
                            Layout.preferredWidth: 240
                        }
                        Text { visible: updatesRoot.op.needsAccountCode === true; text: updatesRoot.op.accountCodeLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TP_CODE");
                            id: opProofCode
                            objectName: "opProofCode"
                            visible: updatesRoot.op.needsAccountCode === true
                            maximumLength: 20
                            Layout.preferredWidth: 200
                        }
                        RowLayout {
                            spacing: 8
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_OP_YES");
                                objectName: "opinConfirmYes"
                                text: updatesRoot.op.confirmYes || ""
                                enabled: (updatesRoot.op.needsPassword !== true || opProofPassword.text.length > 0) && (updatesRoot.op.needsAccountCode !== true || opProofCode.text.trim().length >= 6)
                                onClicked: { suiteBackend.confirmOperatorPinWithProof(opProofPassword.text, opProofCode.text); opProofPassword.clear(); opProofCode.clear() }
                            }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MT_NO"); objectName: "opinConfirmNo"; text: updatesRoot.op.confirmNo || ""; onClicked: { opProofPassword.clear(); opProofCode.clear(); suiteBackend.cancelOperatorPin() } }
                        }
                    }
                }
                ColumnLayout {
                    visible: updatesRoot.op.loaded === true && updatesRoot.op.orderShown === true
                    Layout.fillWidth: true
                    spacing: 4
                    Text { text: updatesRoot.op.resetHint || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Text { objectName: "opinOrderText"; visible: (updatesRoot.op.orderText || "") !== ""; text: updatesRoot.op.orderText || ""; color: "#7f8ea1"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_OP_RESET"); objectName: "opinReset"; text: updatesRoot.op.resetButton || ""; enabled: updatesRoot.op.canOrder === true; onClicked: suiteBackend.askOperatorPinReset() }
                }
                Card {
                    objectName: "opinResetConfirm"
                    visible: (updatesRoot.op.resetConfirm || "") !== ""
                    Layout.fillWidth: true
                    Layout.preferredHeight: opinResetColumn.implicitHeight + 20
                    border.color: window.amber
                    ColumnLayout {
                        id: opinResetColumn
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.top: parent.top
                        anchors.margins: 10
                        spacing: 6
                        Text { text: updatesRoot.op.resetConfirmTitle || ""; color: window.amber; font.bold: true; font.pixelSize: window.fs(12) }
                        Text { objectName: "opinResetConfirmText"; text: updatesRoot.op.resetConfirm || ""; color: window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { text: updatesRoot.op.resetProofHint || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { text: updatesRoot.op.passwordLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MYPASS2");
                            id: opResetPassword
                            objectName: "opResetPassword"
                            echoMode: pwEyeOpReset.revealed ? TextInput.Normal : TextInput.Password
                            rightPadding: 44
                            EyeButton { id: pwEyeOpReset }
                            Layout.preferredWidth: 240
                        }
                        Text { text: updatesRoot.op.accountCodeLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TP_CODE");
                            id: opResetCode
                            objectName: "opResetCode"
                            inputMethodHints: Qt.ImhDigitsOnly
                            maximumLength: 6
                            Layout.preferredWidth: 200
                        }
                        RowLayout {
                            spacing: 8
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_OP_RESET_YES");
                                objectName: "opinResetYes"
                                text: updatesRoot.op.resetYes || ""
                                enabled: opResetPassword.text.length > 0 && opResetCode.text.trim().length === 6
                                onClicked: { suiteBackend.confirmOperatorPinReset(opResetPassword.text, opResetCode.text); opResetPassword.clear(); opResetCode.clear() }
                            }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MT_NO"); objectName: "opinResetNo"; text: updatesRoot.op.resetNo || ""; onClicked: { opResetPassword.clear(); opResetCode.clear(); suiteBackend.cancelOperatorPinReset() } }
                        }
                    }
                }
                Text { objectName: "opinMessage"; visible: (updatesRoot.op.message || "") !== ""; text: updatesRoot.op.message || ""; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "opinDone"; visible: (updatesRoot.op.done || "") !== ""; text: updatesRoot.op.done || ""; color: "#4fd08a"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }

                // -- Every program installed on the machine. The same switch as above: it only looks until the switch is turned on (off by default). --
                Rectangle { Layout.fillWidth: true; Layout.topMargin: 6; Layout.preferredHeight: 1; color: window.panelBorder }
                RowLayout {
                    Layout.fillWidth: true
                    Text { objectName: "fleetUpdateTitle"; text: updatesRoot.fu.title || ""; color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(14); Layout.fillWidth: true; wrapMode: Text.WordWrap }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_FL_LOOK");
                        objectName: "fleetUpdateLook"
                        text: updatesRoot.fu.lookLabel || ""
                        enabled: updatesRoot.fu.canLook === true
                        onClicked: suiteBackend.lookFleetUpdate()
                    }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_FL_ALL");
                        objectName: "fleetUpdateAll"
                        text: updatesRoot.fu.updateAllLabel || ""
                        enabled: updatesRoot.fu.canUpdateAll === true
                        onClicked: suiteBackend.requestFleetUpdateAll()
                    }
                }
                Text { text: updatesRoot.fu.intro || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "fleetUpdateFailure"; visible: (updatesRoot.fu.failure || "") !== ""; text: updatesRoot.fu.failure || ""; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "fleetUpdateRun"; visible: (updatesRoot.fu.runText || "") !== ""; text: updatesRoot.fu.runText || ""; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Repeater {
                    model: updatesRoot.fu.rows || []
                    delegate: Card {
                        required property var modelData
                        objectName: "fleetUpdateRow_" + modelData.name
                        Layout.fillWidth: true
                        Layout.preferredHeight: fleetUpdateRowColumn.implicitHeight + 20
                        ColumnLayout {
                            id: fleetUpdateRowColumn
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.top: parent.top
                            anchors.margins: 10
                            spacing: 4
                            RowLayout {
                                Layout.fillWidth: true
                                Text { text: modelData.name; color: window.cyan; font.bold: true; font.family: "Cascadia Mono"; font.pixelSize: window.fs(12); Layout.fillWidth: true; elide: Text.ElideRight }
                                Text { objectName: "fleetUpdateAction_" + modelData.name; text: modelData.actionLabel; color: modelData.action === "update" ? window.amber : modelData.action === "current" ? "#4fd08a" : "#7f8ea1"; font.pixelSize: window.fs(11) }
                            }
                            Text {
                                text: (updatesRoot.fu.columns[1] || "") + ": " + modelData.installed + "    " + (updatesRoot.fu.columns[2] || "") + ": " + modelData.latest
                                color: window.textPrimary; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true
                            }
                            Text { visible: modelData.reason !== ""; text: modelData.reason; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            Text { objectName: "fleetUpdateProgress_" + modelData.name; visible: modelData.showsProgress === true; text: modelData.progressText; color: modelData.tone === "bad" ? "#ee6b80" : modelData.tone === "good" ? "#4fd08a" : modelData.tone === "unknown" ? window.amber : window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            Rectangle {
                                visible: modelData.showsProgress === true
                                Layout.fillWidth: true
                                Layout.preferredHeight: 4
                                radius: 2
                                color: "#1a2433"
                                Rectangle { width: parent.width * modelData.progress; height: parent.height; radius: 2; color: window.cyan }
                            }
                            Text { visible: modelData.detail !== ""; text: modelData.detail; color: "#7f8ea1"; font.family: "Cascadia Mono"; font.pixelSize: window.fs(9); wrapMode: Text.WrapAnywhere; Layout.fillWidth: true }
                            Text { objectName: "fleetUpdateUnit_" + modelData.name; visible: modelData.unitWarning !== ""; text: modelData.unitWarning; color: window.amber; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_FL_RESUME"); objectName: "fleetUpdateTakeUp_" + modelData.name; visible: modelData.canTakeUp === true; text: updatesRoot.fu.takeUpLabel || ""; onClicked: suiteBackend.requestFleetTakeUp(modelData.name) }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_FL_BACK"); objectName: "fleetUpdateGoBack_" + modelData.name; visible: modelData.canGoBack === true; text: updatesRoot.fu.goBackLabel || ""; onClicked: suiteBackend.requestFleetGoBack(modelData.name) }
                        }
                    }
                }
                Text { objectName: "fleetUpdateDisk"; visible: (updatesRoot.fu.disk || "") !== ""; text: updatesRoot.fu.disk || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "fleetUpdateDiskLow"; visible: (updatesRoot.fu.diskLow || "") !== ""; text: updatesRoot.fu.diskLow || ""; color: window.amber; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "fleetUpdateSigned"; visible: (updatesRoot.fu.signedLine || "") !== ""; text: updatesRoot.fu.signedLine || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "fleetUpdateMode"; visible: (updatesRoot.fu.mode || "") !== ""; text: updatesRoot.fu.mode || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Card {
                    objectName: "fleetUpdateConfirm"
                    visible: (updatesRoot.fu.confirm || "") !== ""
                    Layout.fillWidth: true
                    Layout.preferredHeight: fleetUpdateConfirmColumn.implicitHeight + 20
                    border.color: window.amber
                    ColumnLayout {
                        id: fleetUpdateConfirmColumn
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.top: parent.top
                        anchors.margins: 10
                        spacing: 6
                        Text { text: updatesRoot.fu.confirmTitle || ""; color: window.amber; font.bold: true; font.pixelSize: window.fs(12) }
                        Text { objectName: "fleetUpdateConfirmText"; text: updatesRoot.fu.confirm || ""; color: window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: updatesRoot.fu.needsCode === true; text: updatesRoot.fu.codeLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TP_CODE");
                            id: fleetUpdateCode
                            objectName: "fleetUpdateCode"
                            visible: updatesRoot.fu.needsCode === true
                            maximumLength: 6
                            inputMethodHints: Qt.ImhDigitsOnly
                            validator: RegularExpressionValidator { regularExpression: /[0-9]{0,6}/ }
                            Layout.preferredWidth: 140
                        }
                        Text { visible: updatesRoot.fu.needsPassword === true || updatesRoot.fu.needsAccountCode === true; text: updatesRoot.fu.proofHint || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: updatesRoot.fu.needsPassword === true; text: updatesRoot.fu.passwordLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MYPASS2");
                            id: fuProofPassword
                            objectName: "fuProofPassword"
                            visible: updatesRoot.fu.needsPassword === true
                            echoMode: pwEyeFu.revealed ? TextInput.Normal : TextInput.Password
                            rightPadding: 44
                            EyeButton { id: pwEyeFu }
                            Layout.preferredWidth: 240
                        }
                        Text { visible: updatesRoot.fu.needsAccountCode === true; text: updatesRoot.fu.accountCodeLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TP_CODE");
                            id: fuProofCode
                            objectName: "fuProofCode"
                            visible: updatesRoot.fu.needsAccountCode === true
                            maximumLength: 20
                            Layout.preferredWidth: 200
                        }
                        RowLayout {
                            spacing: 8
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_FL_CONFIRM");
                                objectName: "fleetUpdateConfirmYes"
                                text: updatesRoot.fu.confirmYes || ""
                                enabled: (updatesRoot.fu.needsCode !== true || fleetUpdateCode.text.length === 6) && (updatesRoot.fu.needsPassword !== true || fuProofPassword.text.length > 0) && (updatesRoot.fu.needsAccountCode !== true || fuProofCode.text.trim().length >= 6)
                                onClicked: { suiteBackend.confirmFleetUpdateWithProof(fleetUpdateCode.text, fuProofPassword.text, fuProofCode.text); fleetUpdateCode.clear(); fuProofPassword.clear(); fuProofCode.clear() }
                            }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MT_NO"); objectName: "fleetUpdateConfirmNo"; text: updatesRoot.fu.confirmNo || ""; onClicked: { fleetUpdateCode.clear(); fuProofPassword.clear(); fuProofCode.clear(); suiteBackend.cancelFleetUpdate() } }
                        }
                    }
                }
                Text { objectName: "fleetUpdateMessage"; visible: (updatesRoot.fu.message || "") !== ""; text: updatesRoot.fu.message || ""; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "fleetUpdateInterrupted"; visible: (updatesRoot.fu.interrupted || "") !== ""; text: updatesRoot.fu.interrupted || ""; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "fleetUpdateWaiting"; visible: (updatesRoot.fu.waiting || "") !== ""; text: updatesRoot.fu.waiting || ""; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                RowLayout {
                    visible: (updatesRoot.fu.gaveUp || "") !== ""
                    Layout.fillWidth: true
                    spacing: 8
                    Text { objectName: "fleetUpdateGaveUp"; text: updatesRoot.fu.gaveUp || ""; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SU_LOOK"); objectName: "fleetUpdateLookAgain"; text: updatesRoot.fu.lookAgain || ""; onClicked: suiteBackend.lookAgainFleetUpdate() }
                }

                // -- Update from a signed file chosen on this computer, with no GitHub. Installing uses the same switch (off by default). --
                Rectangle { Layout.fillWidth: true; Layout.topMargin: 6; Layout.preferredHeight: 1; color: window.panelBorder }
                Text { objectName: "bundleTitle"; text: updatesRoot.ub.title || ""; color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(14); Layout.fillWidth: true; wrapMode: Text.WordWrap }
                Text { text: updatesRoot.ub.intro || ""; color: "#7f8ea1"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "bundleUnavailable"; visible: (updatesRoot.ub.unavailable || "") !== ""; text: updatesRoot.ub.unavailable || ""; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                FileDialog {
                    options: FileDialog.DontUseNativeDialog
                    popupType: Popup.Item
                    id: bundleFileDialog
                    title: updatesRoot.ub.browseLabel || ""
                    fileMode: FileDialog.OpenFile
                    nameFilters: ["HYDRA-UMC (*.tar)"]
                    onAccepted: suiteBackend.chooseUpdateBundle(selectedFile.toString())
                }
                Text { visible: updatesRoot.ub.loaded === true; text: updatesRoot.ub.chooseLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                RowLayout {
                    visible: updatesRoot.ub.loaded === true
                    Layout.fillWidth: true
                    spacing: 8
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_BU_FILE"); objectName: "bundleBrowse"; text: updatesRoot.ub.browseLabel || ""; enabled: updatesRoot.ub.canChoose === true; onClicked: bundleFileDialog.open() }
                    Text { objectName: "bundleFileName"; text: updatesRoot.ub.fileName || ""; color: "#7f8ea1"; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); elide: Text.ElideMiddle; Layout.fillWidth: true }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_BU_UPLOAD"); objectName: "bundleUpload"; text: updatesRoot.ub.uploadLabel || ""; enabled: updatesRoot.ub.canUpload === true; onClicked: suiteBackend.uploadUpdateBundle() }
                }
                Text { objectName: "bundleTooLarge"; visible: (updatesRoot.ub.tooLarge || "") !== ""; text: updatesRoot.ub.tooLarge || ""; color: window.amber; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "bundleName"; visible: (updatesRoot.ub.name || "") !== ""; text: updatesRoot.ub.name || ""; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "bundleRefused"; visible: (updatesRoot.ub.refused || "") !== ""; text: updatesRoot.ub.refused || ""; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "bundleDowngrade"; visible: (updatesRoot.ub.downgradeWarning || "") !== ""; text: updatesRoot.ub.downgradeWarning || ""; color: window.amber; font.bold: true; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Repeater {
                    model: updatesRoot.ub.rows || []
                    delegate: Card {
                        objectName: "bundleRow_" + modelData.name
                        Layout.fillWidth: true
                        Layout.preferredHeight: bundleRowColumn.implicitHeight + 20
                        ColumnLayout {
                            id: bundleRowColumn
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.top: parent.top
                            anchors.margins: 10
                            spacing: 4
                            property bool open: false
                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 10
                                Text { text: modelData.name; color: window.textPrimary; font.bold: true; font.family: "Cascadia Mono"; font.pixelSize: window.fs(11); Layout.fillWidth: true; elide: Text.ElideRight }
                                Text { text: modelData.installed + " -> " + modelData.latest; color: window.textPrimary; font.family: "Cascadia Mono"; font.pixelSize: window.fs(11) }
                            }
                            Text { visible: modelData.older !== ""; text: modelData.older; color: window.amber; font.pixelSize: window.fs(10) }
                            Text { visible: modelData.reason !== ""; text: modelData.reason; color: "#7f8ea1"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            Text { objectName: "bundleProgress_" + modelData.name; text: modelData.progressText; color: modelData.tone === "bad" ? "#ee6b80" : modelData.tone === "good" ? "#4fd08a" : modelData.tone === "unknown" ? window.amber : window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            Text { visible: modelData.detail !== ""; text: modelData.detail; color: "#556070"; font.family: "Cascadia Mono"; font.pixelSize: window.fs(9); wrapMode: Text.WrapAnywhere; Layout.fillWidth: true }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_BU_CHANGES"); objectName: "bundleChangesButton_" + modelData.name; text: modelData.changesLabel; flat: true; enabled: modelData.changes !== ""; onClicked: bundleRowColumn.open = !bundleRowColumn.open }
                            Text { objectName: "bundleChanges_" + modelData.name; visible: bundleRowColumn.open && modelData.changes !== ""; text: modelData.changes; textFormat: Text.PlainText; color: "#7f8ea1"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        }
                    }
                }
                Text { objectName: "bundleNothing"; visible: (updatesRoot.ub.nothing || "") !== ""; text: updatesRoot.ub.nothing || ""; color: "#7f8ea1"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_BU_INSTALL"); objectName: "bundleInstall"; visible: updatesRoot.ub.showInstall === true; text: updatesRoot.ub.installLabel || ""; enabled: updatesRoot.ub.canInstall === true; onClicked: suiteBackend.requestBundleInstall() }
                Text { objectName: "bundleCheckOnly"; visible: (updatesRoot.ub.checkOnly || "") !== ""; text: updatesRoot.ub.checkOnly || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Card {
                    objectName: "bundleConfirm"
                    visible: (updatesRoot.ub.confirm || "") !== ""
                    Layout.fillWidth: true
                    Layout.preferredHeight: bundleConfirmColumn.implicitHeight + 20
                    border.color: window.amber
                    ColumnLayout {
                        id: bundleConfirmColumn
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.top: parent.top
                        anchors.margins: 10
                        spacing: 6
                        Text { text: updatesRoot.ub.confirmTitle || ""; color: window.amber; font.bold: true; font.pixelSize: window.fs(12) }
                        Text { objectName: "bundleConfirmText"; text: updatesRoot.ub.confirm || ""; textFormat: Text.PlainText; color: window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: updatesRoot.ub.needsBundlePassword === true; text: updatesRoot.ub.bundlePasswordLabel || ""; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_BUNDLEPASS");
                            id: bundlePassword
                            objectName: "bundlePassword"
                            visible: updatesRoot.ub.needsBundlePassword === true
                            echoMode: pwEyeBundle.revealed ? TextInput.Normal : TextInput.Password
                            rightPadding: 44
                            EyeButton { id: pwEyeBundle }
                            Layout.preferredWidth: 240
                        }
                        Text { visible: updatesRoot.ub.needsCode === true; text: updatesRoot.ub.codeLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TP_CODE");
                            id: bundleCode
                            objectName: "bundleCode"
                            visible: updatesRoot.ub.needsCode === true
                            maximumLength: 6
                            inputMethodHints: Qt.ImhDigitsOnly
                            validator: RegularExpressionValidator { regularExpression: /[0-9]{0,6}/ }
                            Layout.preferredWidth: 140
                        }
                        Text { visible: updatesRoot.ub.needsPassword === true || updatesRoot.ub.needsAccountCode === true; text: updatesRoot.ub.proofHint || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: updatesRoot.ub.needsPassword === true; text: updatesRoot.ub.passwordLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MYPASS2");
                            id: ubProofPassword
                            objectName: "ubProofPassword"
                            visible: updatesRoot.ub.needsPassword === true
                            echoMode: pwEyeUbProof.revealed ? TextInput.Normal : TextInput.Password
                            rightPadding: 44
                            EyeButton { id: pwEyeUbProof }
                            Layout.preferredWidth: 240
                        }
                        Text { visible: updatesRoot.ub.needsAccountCode === true; text: updatesRoot.ub.accountCodeLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TP_CODE");
                            id: ubProofCode
                            objectName: "ubProofCode"
                            visible: updatesRoot.ub.needsAccountCode === true
                            maximumLength: 20
                            Layout.preferredWidth: 200
                        }
                        RowLayout {
                            spacing: 8
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_BU_CONFIRM");
                                objectName: "bundleConfirmYes"
                                text: updatesRoot.ub.installLabel || ""
                                enabled: (updatesRoot.ub.needsCode !== true || bundleCode.text.length === 6) && (updatesRoot.ub.needsBundlePassword !== true || bundlePassword.text.length > 0) && (updatesRoot.ub.needsPassword !== true || ubProofPassword.text.length > 0) && (updatesRoot.ub.needsAccountCode !== true || ubProofCode.text.trim().length >= 6)
                                onClicked: { suiteBackend.confirmBundleInstall(bundleCode.text, bundlePassword.text, ubProofPassword.text, ubProofCode.text); bundleCode.clear(); bundlePassword.clear(); ubProofPassword.clear(); ubProofCode.clear() }
                            }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MT_NO"); objectName: "bundleConfirmNo"; text: updatesRoot.ub.confirmNo || ""; onClicked: { bundleCode.clear(); bundlePassword.clear(); ubProofPassword.clear(); ubProofCode.clear(); suiteBackend.cancelBundleInstall() } }
                        }
                    }
                }
                Text { objectName: "bundleMessage"; visible: (updatesRoot.ub.message || "") !== ""; text: updatesRoot.ub.message || ""; textFormat: Text.PlainText; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "bundleRunning"; visible: (updatesRoot.ub.running || "") !== ""; text: updatesRoot.ub.running || ""; color: window.cyan; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "bundleDone"; visible: (updatesRoot.ub.done || "") !== ""; text: updatesRoot.ub.done || ""; color: "#4fd08a"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "bundleFailed"; visible: (updatesRoot.ub.failed || "") !== ""; text: updatesRoot.ub.failed || ""; color: "#ee6b80"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { visible: (updatesRoot.ub.failedDetail || "") !== ""; text: updatesRoot.ub.failedDetail || ""; textFormat: Text.PlainText; color: "#7f8ea1"; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); wrapMode: Text.WrapAnywhere; Layout.fillWidth: true }
                Text { objectName: "bundleInterrupted"; visible: (updatesRoot.ub.interrupted || "") !== ""; text: updatesRoot.ub.interrupted || ""; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "bundleWaiting"; visible: (updatesRoot.ub.waiting || "") !== ""; text: updatesRoot.ub.waiting || ""; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                RowLayout {
                    visible: (updatesRoot.ub.gaveUp || "") !== ""
                    Layout.fillWidth: true
                    spacing: 8
                    Text { objectName: "bundleGaveUp"; text: updatesRoot.ub.gaveUp || ""; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SU_LOOK"); objectName: "bundleLookAgain"; text: updatesRoot.ub.lookAgain || ""; onClicked: suiteBackend.lookAgainUpdateBundle() }
                }

                // -- The Android apps of the phone and of the watch the server hands out, with no GitHub. --
                Rectangle { Layout.fillWidth: true; Layout.topMargin: 6; Layout.preferredHeight: 1; color: window.panelBorder }
                Text { objectName: "appsTitle"; text: updatesRoot.au.title || ""; color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(14); Layout.fillWidth: true; wrapMode: Text.WordWrap }
                Text { text: updatesRoot.au.intro || ""; color: "#7f8ea1"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "appsUnavailable"; visible: (updatesRoot.au.unavailable || "") !== ""; text: updatesRoot.au.unavailable || ""; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Repeater {
                    model: updatesRoot.au.rows || []
                    delegate: RowLayout {
                        objectName: "appsRow_" + modelData.app
                        Layout.fillWidth: true
                        spacing: 10
                        Text { text: modelData.label; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11); Layout.preferredWidth: 110; elide: Text.ElideRight }
                        Text { objectName: "appsVersion_" + modelData.app; text: modelData.version; color: window.textPrimary; font.family: "Cascadia Mono"; font.pixelSize: window.fs(11) }
                        Text { text: modelData.sha256; color: "#556070"; font.family: "Cascadia Mono"; font.pixelSize: window.fs(9) }
                        Text { text: modelData.source; color: "#7f8ea1"; font.pixelSize: window.fs(10); Layout.fillWidth: true; elide: Text.ElideRight }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_APP_REMOVE"); objectName: "appsRemove_" + modelData.app; visible: modelData.canRemove; text: updatesRoot.au.removeLabel || ""; flat: true; onClicked: { var app = modelData.app; window.requestConfirm(updatesRoot.au.removeLabel || "", suiteBackend.uiText("MSG_CONFIRM_REMOVE_APP").replace("{app}", modelData.label), function() { suiteBackend.removeAppUpdate(app, auProofPassword.text, auProofCode.text); auProofPassword.clear(); auProofCode.clear() }, updatesRoot.au.removeLabel || "") } }
                    }
                }
                FileDialog {
                    options: FileDialog.DontUseNativeDialog
                    popupType: Popup.Item
                    id: appFileDialog
                    title: updatesRoot.au.browseLabel || ""
                    fileMode: FileDialog.OpenFile
                    nameFilters: ["Android (*.apk)"]
                    onAccepted: suiteBackend.chooseAppUpdate(selectedFile.toString())
                }
                Text { visible: updatesRoot.au.loaded === true; text: updatesRoot.au.chooseLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { visible: updatesRoot.au.loaded === true && (updatesRoot.au.needsPassword === true || updatesRoot.au.needsAccountCode === true); text: updatesRoot.au.proofHint || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { visible: updatesRoot.au.loaded === true && updatesRoot.au.needsPassword === true; text: updatesRoot.au.passwordLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11) }
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MYPASS2");
                    id: auProofPassword
                    objectName: "auProofPassword"
                    visible: updatesRoot.au.loaded === true && updatesRoot.au.needsPassword === true
                    echoMode: pwEyeAuProof.revealed ? TextInput.Normal : TextInput.Password
                    rightPadding: 44
                    EyeButton { id: pwEyeAuProof }
                    Layout.preferredWidth: 240
                }
                Text { visible: updatesRoot.au.loaded === true && updatesRoot.au.needsAccountCode === true; text: updatesRoot.au.accountCodeLabel || ""; color: window.textPrimary; font.pixelSize: window.fs(11) }
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TP_CODE");
                    id: auProofCode
                    objectName: "auProofCode"
                    visible: updatesRoot.au.loaded === true && updatesRoot.au.needsAccountCode === true
                    maximumLength: 20
                    Layout.preferredWidth: 200
                }
                RowLayout {
                    visible: updatesRoot.au.loaded === true
                    Layout.fillWidth: true
                    spacing: 8
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_APP_FILE"); objectName: "appsBrowse"; text: updatesRoot.au.browseLabel || ""; enabled: updatesRoot.au.canChoose === true; onClicked: appFileDialog.open() }
                    Text { objectName: "appsFileName"; text: updatesRoot.au.fileName || ""; color: "#7f8ea1"; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); elide: Text.ElideMiddle; Layout.fillWidth: true }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_APP_UPLOAD"); objectName: "appsUpload"; text: updatesRoot.au.uploadLabel || ""; enabled: updatesRoot.au.canUpload === true; onClicked: suiteBackend.uploadAppUpdate(auProofPassword.text, auProofCode.text) }
                }
                Text { objectName: "appsTooLarge"; visible: (updatesRoot.au.tooLarge || "") !== ""; text: updatesRoot.au.tooLarge || ""; color: window.amber; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "appsMessage"; visible: (updatesRoot.au.message || "") !== ""; text: updatesRoot.au.message || ""; textFormat: Text.PlainText; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
            }
        }
    }

    Component {
        id: logsComponent
        ColumnLayout {
            width: contentLoader.width
            height: contentLoader.height
            spacing: 10
            Text { text: suiteBackend.uiText("HEADING_LOGS"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                Text { text: suiteBackend.uiText("LBL_LOG_LEVEL"); color: window.muted; font.pixelSize: window.fs(10) }
                ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_LOGLEVEL");
                    id: levelCombo
                    model: suiteBackend.logLevels
                    Layout.preferredWidth: 130
                    onActivated: suiteBackend.setLogLevelFilter(currentText)
                }
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_LG_SEARCH");
                    id: searchField
                    placeholderText: suiteBackend.uiText("LOG_SEARCH_PLACEHOLDER")
                    color: window.textPrimary
                    Layout.fillWidth: true
                    background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                    onTextChanged: suiteBackend.setLogSearchFilter(text)
                }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_LG_CLEAR");
                    text: suiteBackend.uiText("COMMON_CLEAR")
                    onClicked: suiteBackend.clearLogs()
                }
            }
            ListView {
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                model: suiteBackend.logEntries
                onCountChanged: positionViewAtEnd()
                delegate: Text {
                    required property var modelData
                    width: ListView.view.width
                    text: "[" + modelData.level + "] " + modelData.logger + ": " + modelData.message
                    color: modelData.level === "ERROR" || modelData.level === "CRITICAL" ? "#ee6b80"
                        : modelData.level === "WARNING" ? window.amber
                        : modelData.level === "DEBUG" ? "#5f7488" : window.textPrimary
                    font.family: "Cascadia Mono"
                    font.pixelSize: window.fs(10)
                    wrapMode: Text.WrapAnywhere
                }
            }
        }
    }

    Component {
        id: pickAndPlaceComponent
        ColumnLayout {
            width: contentLoader.width
            spacing: 12

            RowLayout {
                Layout.fillWidth: true
                Text { text: suiteBackend.uiText("HEADING_PICK_AND_PLACE"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
                Text { objectName: "pnpNoEquipment"; text: suiteBackend.uiText("NOTE_SETTINGS_NO_EQUIPMENT"); color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Item { Layout.fillWidth: true }
                ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PNP_TYPE");
                    id: pnpMachineCombo
                    Layout.preferredWidth: 190
                    model: suiteBackend.pnpMachineOptions
                    textRole: "label"
                    valueRole: "key"
                    Component.onCompleted: currentIndex = indexOfValue(suiteBackend.pnpMachineType)
                    onActivated: suiteBackend.selectPnpMachine(currentValue)
                }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PNP_RESET"); text: suiteBackend.uiText("BTN_RESET_MODULE"); enabled: suiteBackend.pnpCanReset; onClicked: suiteBackend.resetPnp() }
                ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MOD_ROBOT");
                    id: pnpRobotCombo
                    Layout.preferredWidth: 200
                    model: suiteBackend.pnpRobotOptions
                    textRole: "label"
                    valueRole: "id"
                    Component.onCompleted: currentIndex = indexOfValue(suiteBackend.pnpSelectedRobotId)
                    Connections {
                        target: suiteBackend
                        function onPnpChanged() {
                            var idx = pnpRobotCombo.indexOfValue(suiteBackend.pnpSelectedRobotId)
                            if (idx !== pnpRobotCombo.currentIndex) pnpRobotCombo.currentIndex = idx
                        }
                    }
                    onActivated: suiteBackend.selectPnpRobot(currentValue)
                }
            }

            ColumnLayout {
                visible: !suiteBackend.pnpEnabled
                Layout.alignment: Qt.AlignHCenter
                Layout.topMargin: 40
                spacing: 8
                Text { text: suiteBackend.uiText("LBL_NO_MODULE_ASSIGNED").replace("{machine}", suiteBackend.pnpMachineLabel); color: window.textPrimary; font.bold: true; Layout.alignment: Qt.AlignHCenter }
                Text { text: suiteBackend.uiText("LBL_NO_MODULE_DESC"); color: window.muted; wrapMode: Text.WordWrap; Layout.preferredWidth: 320; horizontalAlignment: Text.AlignHCenter }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PNP_ENABLE"); text: suiteBackend.uiText("BTN_ENABLE_MODULE").replace("{machine}", suiteBackend.pnpMachineLabel); enabled: suiteBackend.pnpHasRobot; onClicked: suiteBackend.enablePnp(); Layout.alignment: Qt.AlignHCenter }
            }

            ColumnLayout {
                visible: suiteBackend.pnpEnabled
                spacing: 10
                RowLayout {
                    Layout.fillWidth: true
                    Text { text: suiteBackend.uiText("GROUP_MODULE_SETTINGS"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12); Layout.fillWidth: true }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MOD_REMOVE");
                        id: pnpRemoveButton
                        text: suiteBackend.uiText("BTN_REMOVE_MODULE")
                        contentItem: Text { text: pnpRemoveButton.text; color: "#f43f5e" }
                        onClicked: suiteBackend.disablePnp()
                    }
                }
                Text { text: suiteBackend.uiText("LBL_PNP_POSE_PREVIEW"); color: window.muted; font.pixelSize: window.fs(10) }
                Text { text: suiteBackend.uiText("LBL_MACHINE_ASSETS_NOTE"); color: window.muted; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 260
                    color: "#ffffff"
                    Component.onCompleted: suiteBackend.refreshVacuumPreview()
                    Connections {
                        target: suiteBackend
                        function onPnpChanged() { if (suiteBackend.activePanel === "pick_and_place") suiteBackend.refreshVacuumPreview() }
                    }
                    Image {
                        anchors.fill: parent
                        fillMode: Image.PreserveAspectFit
                        cache: false
                        source: suiteBackend.vacuumPreviewError === "" && suiteBackend.vacuumPreviewVersion > 0 ? "image://vacuumFrame/" + suiteBackend.vacuumPreviewVersion : ""
                        MouseArea { hoverEnabled: true; ToolTip.visible: containsMouse; ToolTip.delay: 600; ToolTip.text: suiteBackend.uiText("TIP_UI_3DVIEW");
                            anchors.fill: parent
                            property real lastX: 0
                            property real lastY: 0
                            onPressed: function(mouse) { lastX=mouse.x; lastY=mouse.y }
                            onPositionChanged: function(mouse) {
                                if (pressed) suiteBackend.vacuumPreviewOrbit(mouse.x-lastX, mouse.y-lastY)
                                lastX=mouse.x; lastY=mouse.y
                            }
                            onWheel: function(wheel) { suiteBackend.vacuumPreviewZoom(wheel.angleDelta.y > 0 ? .9 : 1.1) }
                        }
                    }
                    Text { anchors.centerIn: parent; text: suiteBackend.vacuumPreviewError; color: "#991b1b" }
                }
                Card {
                    Layout.fillWidth: true
                    Layout.preferredHeight: pnpAxisColumn.implicitHeight + 24
                    ColumnLayout {
                        id: pnpAxisColumn
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 6
                        Repeater {
                            model: suiteBackend.pnpAxisData
                            delegate: RowLayout {
                                required property var modelData
                                Layout.fillWidth: true
                                spacing: 8
                                Text { text: modelData.label; color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 120 }
                                Slider { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PNP_AXIS");
                                    Layout.fillWidth: true
                                    from: modelData.min; to: modelData.max
                                    value: modelData.value
                                    onMoved: suiteBackend.setPnpAxis(modelData.field, Math.round(value))
                                }
                                SpinBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PNP_AXIS");
                                    from: modelData.min; to: modelData.max
                                    value: modelData.value
                                    editable: true
                                    Layout.preferredWidth: 150
                                    onValueModified: suiteBackend.setPnpAxis(modelData.field, value)
                                }
                            }
                        }
                    }
                }
                Item { Layout.fillHeight: true }
            }
        }
    }

    // Reusable checkable toggle-button grid - same shape as the classic
    // panel's own _build_toggle_group() (Fans/Pumps/Valves), and reused
    // for the Endstops grid too (a different column count, same idea).
    component ToggleGrid: GridLayout {
        property var values: []
        property int columns_: 5
        property var onToggle: function(index) {}
        columns: columns_
        columnSpacing: 4
        rowSpacing: 4
        Repeater {
            model: values
            delegate: Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RK_SLOT");
                required property bool modelData
                required property int index
                checkable: true
                checked: modelData
                implicitWidth: 34
                implicitHeight: 30
                text: index + 1
                font.pixelSize: window.fs(10)
                onClicked: onToggle(index)
            }
        }
    }

    Component {
        id: kinematicBrainStageComponent
        Flickable {
            id: kbsFlick
            width: contentLoader.width
            height: contentLoader.height
            contentWidth: width
            contentHeight: kbsColumn.implicitHeight
            clip: true
            ColumnLayout {
                id: kbsColumn
                width: kbsFlick.width
                spacing: 12
                Text { text: suiteBackend.uiText("HEADING_KINEMATIC_BRAIN_STAGE"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
                Text { objectName: "kbsNoEquipment"; text: suiteBackend.uiText("NOTE_SETTINGS_NO_EQUIPMENT"); color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }

                Card {
                    Layout.fillWidth: true
                    Layout.preferredHeight: kbsGantryColumn.implicitHeight + 24
                    ColumnLayout {
                        id: kbsGantryColumn
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 8
                        RowLayout {
                            Text { text: suiteBackend.uiText("LBL_GANTRY"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12); Layout.fillWidth: true }
                            Text { text: suiteBackend.uiText("LBL_STEP"); color: window.muted; font.pixelSize: window.fs(10) }
                            ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_KB_JOG_STEP");
                                id: kbsStepCombo
                                Layout.preferredWidth: 100
                                model: suiteBackend.kbsJogSteps.map(function(s) { return s + " mm" })
                                currentIndex: suiteBackend.kbsJogSteps.indexOf(10.0)
                                onActivated: suiteBackend.setKbsJogStep(suiteBackend.kbsJogSteps[currentIndex])
                            }
                        }
                        RowLayout {
                            spacing: 20
                            Repeater {
                                model: suiteBackend.kbsAxisData
                                delegate: ColumnLayout {
                                    required property var modelData
                                    spacing: 2
                                    Text { text: modelData.label; color: window.muted; font.pixelSize: window.fs(10); Layout.alignment: Qt.AlignHCenter }
                                    Text { text: modelData.value; color: "#f59e0b"; font.family: "Cascadia Mono"; font.pixelSize: window.fs(16); Layout.alignment: Qt.AlignHCenter }
                                    RowLayout {
                                        Layout.alignment: Qt.AlignHCenter
                                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_KB_JOG_NEG"); text: "−"; implicitWidth: 30; onClicked: suiteBackend.jogKbsAxis(modelData.axis, -1) }
                                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_KB_JOG_POS"); text: "+"; implicitWidth: 30; onClicked: suiteBackend.jogKbsAxis(modelData.axis, 1) }
                                    }
                                }
                            }
                            Item { Layout.fillWidth: true }
                        }
                        RowLayout {
                            spacing: 8
                            Text { text: suiteBackend.uiText("LBL_WIDTH_X"); color: window.muted; font.pixelSize: window.fs(10) }
                            SpinBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_KB_TAB_WIDTH"); from: 100; to: 5000; value: suiteBackend.kbsTableWidth; editable: true; Layout.preferredWidth: 130; onValueModified: suiteBackend.setKbsTableSize("width", value) }
                            Text { text: suiteBackend.uiText("LBL_LENGTH_Y"); color: window.muted; font.pixelSize: window.fs(10) }
                            SpinBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_KB_TAB_LENGTH"); from: 100; to: 5000; value: suiteBackend.kbsTableLength; editable: true; Layout.preferredWidth: 130; onValueModified: suiteBackend.setKbsTableSize("length", value) }
                            Text { text: suiteBackend.uiText("LBL_HEIGHT_Z"); color: window.muted; font.pixelSize: window.fs(10) }
                            SpinBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_KB_TAB_HEIGHT"); from: 10; to: 1000; value: suiteBackend.kbsTableHeight; editable: true; Layout.preferredWidth: 130; onValueModified: suiteBackend.setKbsTableSize("height", value) }
                        }
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 12
                    Card {
                        Layout.preferredWidth: 320
                        Layout.preferredHeight: kbsBedColumn.implicitHeight + 24
                        ColumnLayout {
                            id: kbsBedColumn
                            anchors.fill: parent
                            anchors.margins: 12
                            spacing: 6
                            Text { text: suiteBackend.uiText("HEADING_HEATED_BED"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                            RowLayout { Text { text: suiteBackend.uiText("LBL_THERMISTOR_1"); color: window.muted; font.pixelSize: window.fs(10); Layout.fillWidth: true } Text { text: suiteBackend.kbsTherm1; color: window.textPrimary; font.family: "Cascadia Mono"; font.pixelSize: window.fs(12) } }
                            RowLayout { Text { text: suiteBackend.uiText("LBL_THERMISTOR_2"); color: window.muted; font.pixelSize: window.fs(10); Layout.fillWidth: true } Text { text: suiteBackend.kbsTherm2; color: window.textPrimary; font.family: "Cascadia Mono"; font.pixelSize: window.fs(12) } }
                            RowLayout {
                                Text { text: suiteBackend.uiText("LBL_TARGET_TEMP"); color: window.muted; font.pixelSize: window.fs(10) }
                                SpinBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_KB_BED_TARGET"); from: 0; to: suiteBackend.kbsBedCeiling; value: suiteBackend.kbsTargetTemp; editable: true; Layout.preferredWidth: 110; onValueModified: suiteBackend.setKbsTargetTemp(value) }
                                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_KB_BED_SSR");
                                    objectName: "kbsSsrButton"
                                    text: suiteBackend.kbsSsrOn ? suiteBackend.uiText("BTN_SSR_ON") : suiteBackend.uiText("BTN_SSR_OFF")
                                    // Switching the heater on switches 230 V mains: it asks first. Off never asks.
                                    onClicked: suiteBackend.kbsSsrOn
                                        ? suiteBackend.toggleKbsSsr()
                                        : window.requestConfirm(suiteBackend.uiText("LBL_SSR_CONFIRM_TITLE"), suiteBackend.uiText("MSG_SSR_CONFIRM"), function() { suiteBackend.toggleKbsSsr() }, suiteBackend.uiText("BTN_SSR_ON"))
                                }
                            }
                        }
                    }
                    Card {
                        Layout.preferredWidth: 260
                        Layout.preferredHeight: kbsAtcColumn.implicitHeight + 24
                        ColumnLayout {
                            id: kbsAtcColumn
                            anchors.fill: parent
                            anchors.margins: 12
                            spacing: 6
                            Text { text: suiteBackend.uiText("LBL_ATC_REVOLVER_E0"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                            RowLayout {
                                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_KB_ATC_PREV"); text: "◀"; implicitWidth: 32; onClicked: suiteBackend.stepKbsAtc(-1) }
                                Text { text: suiteBackend.kbsAtcIndex; color: "#a78bfa"; font.family: "Cascadia Mono"; font.pixelSize: window.fs(18); Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter }
                                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_KB_ATC_NEXT"); text: "▶"; implicitWidth: 32; onClicked: suiteBackend.stepKbsAtc(1) }
                            }
                            RowLayout {
                                Text { text: suiteBackend.uiText("LBL_TOOL_COUNT"); color: window.muted; font.pixelSize: window.fs(10) }
                                SpinBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_KB_TOOL_COUNT"); from: 2; to: 16; value: suiteBackend.kbsToolCount; editable: true; Layout.preferredWidth: 100; onValueModified: suiteBackend.setKbsToolCount(value) }
                            }
                            Text { text: suiteBackend.kbsHomed ? suiteBackend.uiText("LBL_HOMED") : suiteBackend.uiText("LBL_NOT_HOMED"); color: suiteBackend.kbsHomed ? window.green : window.amber; font.pixelSize: window.fs(10) }
                        }
                    }
                }

                Card {
                    Layout.fillWidth: true
                    Layout.preferredHeight: kbsConveyorRow.implicitHeight + 24
                    RowLayout {
                        id: kbsConveyorRow
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 10
                        Text { text: suiteBackend.uiText("LBL_CONVEYOR"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                        Text { text: suiteBackend.uiText("LBL_CONVEYOR_NOT_INSTALLED"); color: window.muted; visible: !suiteBackend.kbsConveyorInstalled; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_KB_CONV_INSTALL"); text: suiteBackend.uiText("BTN_MARK_INSTALLED"); visible: !suiteBackend.kbsConveyorInstalled; onClicked: suiteBackend.installKbsConveyor() }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_KB_CONV_RUN");
                            visible: suiteBackend.kbsConveyorInstalled
                            text: suiteBackend.kbsConveyorRunning ? suiteBackend.uiText("LBL_RUNNING") : suiteBackend.uiText("LBL_STOPPED")
                            onClicked: suiteBackend.toggleKbsConveyorRun()
                        }
                        Slider { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_KB_CONV_SPEED");
                            visible: suiteBackend.kbsConveyorInstalled
                            Layout.fillWidth: true
                            from: 0; to: 100
                            value: suiteBackend.kbsConveyorSpeed
                            onMoved: suiteBackend.setKbsConveyorSpeed(Math.round(value))
                        }
                        Text { visible: suiteBackend.kbsConveyorInstalled; text: suiteBackend.kbsConveyorSpeed + "%"; color: window.textPrimary; font.family: "Cascadia Mono"; Layout.preferredWidth: 40 }
                    }
                }

                Card {
                    Layout.fillWidth: true
                    Layout.preferredHeight: kbsEndstopColumn.implicitHeight + 24
                    ColumnLayout {
                        id: kbsEndstopColumn
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_ENDSTOPS"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                        GridLayout {
                            columns: 6
                            columnSpacing: 6
                            rowSpacing: 6
                            Repeater {
                                model: suiteBackend.kbsEndstopData
                                // Endstops are inputs read from the machine: shown, never set from here.
                                delegate: Rectangle {
                                    required property var modelData
                                    objectName: "endstop_" + modelData.key
                                    implicitWidth: 120
                                    implicitHeight: 28
                                    radius: 6
                                    color: modelData.active ? "#3a1018" : window.panelAlt
                                    border.width: 1
                                    border.color: modelData.active ? "#ee6b80" : window.panelBorder
                                    Text {
                                        anchors.centerIn: parent
                                        text: modelData.label
                                        color: modelData.active ? "#ee6b80" : window.muted
                                        font.pixelSize: window.fs(9)
                                        font.bold: modelData.active
                                    }
                                }
                            }
                        }
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 12
                    Card {
                        Layout.preferredWidth: 200
                        Layout.preferredHeight: kbsFansColumn.implicitHeight + 24
                        ColumnLayout {
                            id: kbsFansColumn
                            anchors.fill: parent
                            anchors.margins: 12
                            spacing: 6
                            Text { text: suiteBackend.uiText("LBL_FANS"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                            ToggleGrid { values: suiteBackend.kbsFans; columns_: 5; onToggle: function(i) { suiteBackend.toggleKbsFan(i) } }
                        }
                    }
                    Card {
                        Layout.preferredWidth: 220
                        Layout.preferredHeight: kbsPumpsColumn.implicitHeight + 24
                        ColumnLayout {
                            id: kbsPumpsColumn
                            anchors.fill: parent
                            anchors.margins: 12
                            spacing: 6
                            Text { text: suiteBackend.uiText("LBL_PUMPS"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                            ToggleGrid { values: suiteBackend.kbsPumps; columns_: 5; onToggle: function(i) { suiteBackend.toggleKbsPump(i) } }
                        }
                    }
                    Card {
                        Layout.preferredWidth: 220
                        Layout.preferredHeight: kbsValvesColumn.implicitHeight + 24
                        ColumnLayout {
                            id: kbsValvesColumn
                            anchors.fill: parent
                            anchors.margins: 12
                            spacing: 6
                            Text { text: suiteBackend.uiText("LBL_VALVES"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                            ToggleGrid { values: suiteBackend.kbsValves; columns_: 5; onToggle: function(i) { suiteBackend.toggleKbsValve(i) } }
                        }
                    }
                    Item { Layout.fillWidth: true }
                }
                Item { Layout.preferredHeight: 20 }
            }
        }
    }

    // Shared shape behind CNC/Laser/HeatedBed/VacuumTable - mirrors
    // the former ModuleConfigPanel exactly (robot
    // selector, enable/disable, width/length, reset), with the two real
    // "extra" shapes (heated_bed/vacuum_table) gated by
    // suiteBackend.moduleExtraKind instead of 4 separate QML files. The
    // right-hand "3D Live View" isn't ported, same real, separate
    // omission as every panel in this family (xy_table/pick_and_place).
    // Reused for all 4 real nav keys via the Loader below.
    Component {
        id: moduleConfigComponent
        ColumnLayout {
            width: contentLoader.width
            spacing: 12

            RowLayout {
                Layout.fillWidth: true
                Text { text: suiteBackend.uiText(suiteBackend.moduleHeadingKey); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
                Item { Layout.fillWidth: true }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MODRESET"); text: suiteBackend.uiText("BTN_RESET_MODULE"); enabled: suiteBackend.moduleEnabled; onClicked: window.requestConfirm(suiteBackend.uiText("BTN_RESET_MODULE"), suiteBackend.uiText("MSG_CONFIRM_RESET_MODULE"), function() { suiteBackend.resetModuleConfig() }, suiteBackend.uiText("BTN_RESET_MODULE")) }
                ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MOD_ROBOT");
                    id: moduleRobotCombo
                    Layout.preferredWidth: 200
                    model: suiteBackend.moduleRobotOptions
                    textRole: "label"
                    valueRole: "id"
                    Component.onCompleted: currentIndex = indexOfValue(suiteBackend.moduleSelectedRobotId)
                    Connections {
                        target: suiteBackend
                        function onModuleChanged() {
                            var idx = moduleRobotCombo.indexOfValue(suiteBackend.moduleSelectedRobotId)
                            if (idx !== moduleRobotCombo.currentIndex) moduleRobotCombo.currentIndex = idx
                        }
                    }
                    onActivated: suiteBackend.selectModuleRobot(currentValue)
                }
            }

            Text { objectName: "moduleNoEquipment"; visible: suiteBackend.moduleHeadingKey === "HEADING_HEATED_BED" || suiteBackend.moduleHeadingKey === "HEADING_VACUUM_TABLE"; text: suiteBackend.uiText("NOTE_SETTINGS_NO_EQUIPMENT"); color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }

            ColumnLayout {
                visible: !suiteBackend.moduleEnabled
                Layout.alignment: Qt.AlignHCenter
                Layout.topMargin: 40
                spacing: 8
                Text { text: suiteBackend.uiText("LBL_NO_MODULE_ASSIGNED").replace("{machine}", suiteBackend.moduleMachineName); color: window.textPrimary; font.bold: true; Layout.alignment: Qt.AlignHCenter }
                Text { text: suiteBackend.uiText("LBL_NO_MODULE_DESC"); color: window.muted; wrapMode: Text.WordWrap; Layout.preferredWidth: 320; horizontalAlignment: Text.AlignHCenter }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MODADD"); text: suiteBackend.uiText("BTN_ENABLE_MODULE").replace("{machine}", suiteBackend.moduleMachineName); enabled: suiteBackend.moduleHasRobot; onClicked: suiteBackend.enableModuleConfig(); Layout.alignment: Qt.AlignHCenter }
            }

            ColumnLayout {
                visible: suiteBackend.moduleEnabled
                spacing: 10
                Card {
                    Layout.fillWidth: true
                    Layout.preferredHeight: moduleSettingsColumn.implicitHeight + 24
                    ColumnLayout {
                        id: moduleSettingsColumn
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 8
                        RowLayout {
                            Text { text: suiteBackend.uiText("GROUP_MODULE_SETTINGS"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12); Layout.fillWidth: true }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MOD_REMOVE");
                                id: moduleRemoveButton
                                text: suiteBackend.uiText("BTN_REMOVE_MODULE")
                                contentItem: Text { text: moduleRemoveButton.text; color: "#f43f5e" }
                                onClicked: window.requestConfirm(suiteBackend.uiText("BTN_REMOVE_MODULE"), suiteBackend.uiText("MSG_CONFIRM_REMOVE_MODULE"), function() { suiteBackend.disableModuleConfig() }, suiteBackend.uiText("BTN_REMOVE_MODULE"))
                            }
                        }
                        ColumnLayout {
                            visible: suiteBackend.moduleExtraKind === "vacuum_table"
                            Layout.fillWidth: true
                            Text { text: suiteBackend.uiText("LBL_VACUUM_MODEL"); color: window.textPrimary }
                            ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_VT_MODEL");
                                id: vacuumModelCombo
                                Layout.fillWidth: true
                                model: suiteBackend.vacuumModelOptions
                                textRole: "label"
                                valueRole: "id"
                                Component.onCompleted: currentIndex = indexOfValue(suiteBackend.vacuumModelId)
                                Connections {
                                    target: suiteBackend
                                    function onModuleChanged() { vacuumModelCombo.currentIndex = vacuumModelCombo.indexOfValue(suiteBackend.vacuumModelId) }
                                }
                                onActivated: suiteBackend.selectVacuumModel(currentValue)
                            }
                            Text { text: suiteBackend.uiText("LBL_VACUUM_MODEL_NOTE"); color: window.muted; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        }
                        ColumnLayout {
                            visible: suiteBackend.moduleExtraKind === "heated_bed"
                            Layout.fillWidth: true
                            Text { text: suiteBackend.uiText("LBL_HEATED_MODEL"); color: window.textPrimary }
                            ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_HB_MODEL");
                                id: heatedModelCombo
                                Layout.fillWidth: true
                                model: suiteBackend.heatedModelOptions
                                textRole: "label"
                                valueRole: "id"
                                Component.onCompleted: currentIndex = indexOfValue(suiteBackend.heatedModelId)
                                Connections {
                                    target: suiteBackend
                                    function onModuleChanged() { heatedModelCombo.currentIndex = heatedModelCombo.indexOfValue(suiteBackend.heatedModelId) }
                                }
                                onActivated: suiteBackend.selectHeatedModel(currentValue)
                            }
                            Text { text: suiteBackend.uiText("LBL_HEATED_MODEL_NOTE"); color: window.muted; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        }
                        RowLayout {
                            spacing: 8
                            Text { text: suiteBackend.uiText("LBL_WIDTH_X"); color: window.muted; font.pixelSize: window.fs(10) }
                            SpinBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MODWIDTH"); from: suiteBackend.moduleExtraKind === "heated_bed" ? 25 : 10; to: 5000; stepSize: ["vacuum_table", "heated_bed"].indexOf(suiteBackend.moduleExtraKind) >= 0 ? 5 : 10; value: suiteBackend.moduleWidth; editable: true; Layout.preferredWidth: 130; onValueModified: suiteBackend.setModuleWidth(value) }
                            Text { text: suiteBackend.uiText("LBL_LENGTH_Y"); color: window.muted; font.pixelSize: window.fs(10) }
                            SpinBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MODLENGTH"); from: suiteBackend.moduleExtraKind === "heated_bed" ? 25 : 10; to: 5000; stepSize: ["vacuum_table", "heated_bed"].indexOf(suiteBackend.moduleExtraKind) >= 0 ? 5 : 10; value: suiteBackend.moduleLength; editable: true; Layout.preferredWidth: 130; onValueModified: suiteBackend.setModuleLength(value) }
                        }
                    }
                }

                Card {
                    visible: suiteBackend.moduleExtraKind === "heated_bed"
                    Layout.fillWidth: true
                    Layout.preferredHeight: heatingColumn.implicitHeight + 24
                    ColumnLayout {
                        id: heatingColumn
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 8
                        Text { text: suiteBackend.uiText("GROUP_HEATING_CONTROLS"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                        RowLayout {
                            Text { text: suiteBackend.uiText("LBL_TARGET_TEMP"); color: window.muted; font.pixelSize: window.fs(10) }
                            SpinBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_KB_BED_TARGET"); from: 0; to: suiteBackend.moduleBedCeiling; value: suiteBackend.moduleTargetTemp; editable: true; Layout.preferredWidth: 110; onValueModified: suiteBackend.setModuleTargetTemp(value) }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_KB_BED_SSR");
                                objectName: "moduleSsrButton"
                                text: suiteBackend.moduleSsrOn ? suiteBackend.uiText("BTN_SSR_ON") : suiteBackend.uiText("BTN_SSR_OFF")
                                onClicked: suiteBackend.moduleSsrOn
                                    ? suiteBackend.toggleModuleSsr()
                                    : window.requestConfirm(suiteBackend.uiText("LBL_SSR_CONFIRM_TITLE"), suiteBackend.uiText("MSG_SSR_CONFIRM"), function() { suiteBackend.toggleModuleSsr() }, suiteBackend.uiText("BTN_SSR_ON"))
                            }
                        }
                        RowLayout {
                            spacing: 20
                            ColumnLayout {
                                spacing: 2
                                Text { text: suiteBackend.uiText("LBL_THERMISTOR_1"); color: window.muted; font.pixelSize: window.fs(9) }
                                Text { text: suiteBackend.moduleTherm1; color: "#fb923c"; font.family: "Cascadia Mono"; font.pixelSize: window.fs(14) }
                            }
                            ColumnLayout {
                                spacing: 2
                                Text { text: suiteBackend.uiText("LBL_THERMISTOR_2"); color: window.muted; font.pixelSize: window.fs(9) }
                                Text { text: suiteBackend.moduleTherm2; color: "#fb923c"; font.family: "Cascadia Mono"; font.pixelSize: window.fs(14) }
                            }
                        }
                    }
                }

                Card {
                    visible: suiteBackend.moduleExtraKind === "vacuum_table"
                    Layout.fillWidth: true
                    Layout.preferredHeight: vacuumRow.implicitHeight + 24
                    RowLayout {
                        id: vacuumRow
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 10
                        Text { text: suiteBackend.uiText("GROUP_VACUUM_CONTROLS"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_VT_PUMP");
                            text: suiteBackend.modulePumpOn ? suiteBackend.uiText("BTN_PUMP_ON") : suiteBackend.uiText("BTN_PUMP_OFF")
                            checkable: true
                            checked: suiteBackend.modulePumpOn
                            onClicked: suiteBackend.toggleModulePump()
                        }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_VT_VALVE");
                            text: suiteBackend.moduleValveOn ? suiteBackend.uiText("BTN_VALVE_OPEN") : suiteBackend.uiText("BTN_VALVE_CLOSED")
                            checkable: true
                            checked: suiteBackend.moduleValveOn
                            onClicked: suiteBackend.toggleModuleValve()
                        }
                        Item { Layout.fillWidth: true }
                    }
                }
                Rectangle {
                    id: vacuumPreview
                    visible: ["vacuum_table", "heated_bed", "cnc", "laser"].indexOf(suiteBackend.moduleExtraKind) >= 0
                    Layout.fillWidth: true
                    Layout.preferredHeight: 320
                    color: "#ffffff"
                    Text {
                        anchors.top: parent.top; anchors.left: parent.left; anchors.right: parent.right
                        z: 2
                        visible: ["cnc","laser"].indexOf(suiteBackend.moduleExtraKind) >= 0
                        text: suiteBackend.uiText("LBL_MACHINE_ASSETS_NOTE")
                        color: "#334155"; wrapMode: Text.WordWrap; font.pixelSize: window.fs(11)
                    }
                    Component.onCompleted: if (visible) suiteBackend.refreshVacuumPreview()
                    onVisibleChanged: if (visible) suiteBackend.refreshVacuumPreview()
                    Connections {
                        target: suiteBackend
                        function onModuleChanged() { if (vacuumPreview.visible) suiteBackend.refreshVacuumPreview() }
                    }
                    Image {
                        anchors.fill: parent
                        fillMode: Image.PreserveAspectFit
                        cache: false
                        source: vacuumPreview.visible && suiteBackend.vacuumPreviewVersion > 0 && suiteBackend.vacuumPreviewError === "" ? "image://vacuumFrame/" + suiteBackend.vacuumPreviewVersion : ""
                        MouseArea { hoverEnabled: true; ToolTip.visible: containsMouse; ToolTip.delay: 600; ToolTip.text: suiteBackend.uiText("TIP_UI_3DVIEW");
                            anchors.fill: parent
                            property real lastX: 0
                            property real lastY: 0
                            onPressed: function(mouse) { lastX = mouse.x; lastY = mouse.y }
                            onPositionChanged: function(mouse) {
                                if (pressed) suiteBackend.vacuumPreviewOrbit(mouse.x-lastX, mouse.y-lastY)
                                lastX = mouse.x; lastY = mouse.y
                            }
                            onWheel: function(wheel) { suiteBackend.vacuumPreviewZoom(wheel.angleDelta.y > 0 ? 0.9 : 1.1) }
                        }
                    }
                    Text { anchors.centerIn: parent; width: parent.width-32; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter; text: suiteBackend.vacuumPreviewError; color: "#991b1b" }
                }
                Item { Layout.fillHeight: true }
            }
        }
    }

    // Real 6-joint (+ optional table tx/ty) position editor, reused for
    // both a panel slot's own position AND the revolver's base pickup
    // position - mirrors the former atc_tools panel's reusable PositionEditor
    // widget. Integer degrees/mm, matching the classic panel's own
    // QSpinBox (not a DecimalSpinBox - ATC positions are whole numbers
    // there too).
    component AtcPosFields: Flow {
        property var fields: []
        property string slotKey: ""
        Layout.fillWidth: true
        spacing: 8
        Repeater {
            model: fields
            delegate: ColumnLayout {
                required property var modelData
                spacing: 1
                Text { text: modelData.label; color: window.muted; font.pixelSize: window.fs(8) }
                SpinBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_ATCPOS");
                    from: modelData.min; to: modelData.max
                    value: Math.round(modelData.value)
                    editable: true
                    // Wide enough for the longest value: a SpinBox that is too narrow clips a multi-digit value down to its last digit(s), and the table mm fields
                    // need up to 5 digits/sign ("-2000"), so this one gets extra room over the joint fields' own "-180".
                    Layout.preferredWidth: 150
                    onValueModified: suiteBackend.setAtcPosField(slotKey, modelData.field, value)
                }
            }
        }
    }

    // Real from-scratch 2D graphic (grid of tool slots, or a circular
    // revolver layout) - a hand-drawn QML Canvas mirroring
    // the former atc_tools panel's AtcGraphicsWidget (QPainter) 1:1 in
    // structure and color, same "Canvas over a 3D/charting dependency"
    // choice already used by ecosystem_telemetry's own chart.
    Component {
        id: atcGraphicsComponent
        Canvas {
            id: atcCanvas
            function roundRect(ctx, x, y, w, h, r) {
                ctx.beginPath()
                ctx.moveTo(x + r, y)
                ctx.arcTo(x + w, y, x + w, y + h, r)
                ctx.arcTo(x + w, y + h, x, y + h, r)
                ctx.arcTo(x, y + h, x, y, r)
                ctx.arcTo(x, y, x + w, y, r)
                ctx.closePath()
            }
            Connections {
                target: suiteBackend
                function onAtcChanged() { atcCanvas.requestPaint() }
            }
            onPaint: {
                var ctx = getContext("2d")
                ctx.fillStyle = "#0f172a"
                ctx.fillRect(0, 0, width, height)
                var slots = suiteBackend.atcSlotsData
                var hasToolAt = {}
                for (var i = 0; i < slots.length; i++) hasToolAt[slots[i].slot] = slots[i].tool !== "None"

                if (suiteBackend.atcIsPanel) {
                    var parts = suiteBackend.atcPanelGrid.split("x")
                    var rows = Math.max(1, parseInt(parts[0]) || 2)
                    var cols = Math.max(1, parseInt(parts[1]) || 2)
                    var margin = 20
                    var cell = Math.max(1, Math.min((width - margin * 2) / cols, (height - margin * 2) / rows, 90))
                    var gap = Math.max(2, cell / 8)
                    var totalW = cell * cols + gap * (cols - 1)
                    var totalH = cell * rows + gap * (rows - 1)
                    var originX = (width - totalW) / 2
                    var originY = (height - totalH) / 2
                    for (var idx = 0; idx < rows * cols; idx++) {
                        var r = Math.floor(idx / cols), c = idx % cols
                        var x = originX + c * (cell + gap)
                        var y = originY + r * (cell + gap)
                        var hasTool = !!hasToolAt[idx]
                        ctx.lineWidth = 2
                        ctx.strokeStyle = hasTool ? "#0ea5e9" : "#334155"
                        ctx.setLineDash(hasTool ? [] : [4, 3])
                        ctx.fillStyle = hasTool ? "#082f49" : "#0f172a"
                        roundRect(ctx, x, y, cell, cell, 6)
                        ctx.fill(); ctx.stroke()
                        ctx.setLineDash([])
                        ctx.fillStyle = "#64748b"
                        ctx.font = "11px sans-serif"
                        ctx.textAlign = "left"
                        ctx.fillText(String(idx + 1), x, y - 4)
                        if (hasTool) {
                            var dotR = Math.max(4, cell / 6)
                            ctx.fillStyle = "#38bdf8"
                            ctx.beginPath(); ctx.arc(x + cell / 2, y + cell / 2, dotR, 0, Math.PI * 2); ctx.fill()
                        }
                    }
                } else {
                    var slotsN = Math.max(1, suiteBackend.atcRevolverSlots)
                    var radius = Math.max(70, Math.min(width, height) / 2 - 40)
                    var cx = width / 2, cy = height / 2
                    ctx.lineWidth = 4
                    ctx.strokeStyle = "#334155"
                    ctx.setLineDash([])
                    ctx.fillStyle = "#1e293b"
                    ctx.beginPath(); ctx.arc(cx, cy, radius, 0, Math.PI * 2); ctx.fill(); ctx.stroke()
                    var hubR = Math.max(20, radius * 0.18)
                    ctx.fillStyle = "#334155"
                    ctx.beginPath(); ctx.arc(cx, cy, hubR, 0, Math.PI * 2); ctx.fill()
                    for (var s = 0; s < slotsN; s++) {
                        var angle = (s / slotsN) * Math.PI * 2 - Math.PI / 2
                        var sx = cx + Math.cos(angle) * radius
                        var sy = cy + Math.sin(angle) * radius
                        var hasT = !!hasToolAt[s]
                        var slotR = Math.max(14, radius * 0.16)
                        ctx.lineWidth = 2
                        ctx.strokeStyle = hasT ? "#0ea5e9" : "#334155"
                        ctx.setLineDash(hasT ? [] : [4, 3])
                        ctx.fillStyle = hasT ? "#082f49" : "#0f172a"
                        ctx.beginPath(); ctx.arc(sx, sy, slotR, 0, Math.PI * 2); ctx.fill(); ctx.stroke()
                        ctx.setLineDash([])
                        ctx.fillStyle = "#64748b"
                        ctx.font = "10px sans-serif"
                        ctx.textAlign = "center"
                        ctx.fillText(String(s + 1), sx, sy - slotR - 4)
                        if (hasT) {
                            var dR = Math.max(3, slotR * 0.4)
                            ctx.fillStyle = "#38bdf8"
                            ctx.beginPath(); ctx.arc(sx, sy, dR, 0, Math.PI * 2); ctx.fill()
                        }
                    }
                }
            }
        }
    }

    FileDialog {
        options: FileDialog.DontUseNativeDialog
        popupType: Popup.Item
        id: atcSaveDialog
        title: suiteBackend.uiText("BTN_SAVE_CONFIG")
        fileMode: FileDialog.SaveFile
        nameFilters: ["JSON (*.json)"]
        onAccepted: suiteBackend.saveAtcConfig(selectedFile.toString())
    }
    FileDialog {
        options: FileDialog.DontUseNativeDialog
        popupType: Popup.Item
        id: atcLoadDialog
        title: suiteBackend.uiText("BTN_LOAD_CONFIG")
        fileMode: FileDialog.OpenFile
        nameFilters: ["JSON (*.json)"]
        onAccepted: suiteBackend.loadAtcConfig(selectedFile.toString())
    }

    Component {
        id: atcComponent
        ColumnLayout {
            width: contentLoader.width
            height: contentLoader.height
            spacing: 12

            RowLayout {
                Layout.fillWidth: true
                Text { text: suiteBackend.uiText("HEADING_ATC"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
                Item { Layout.fillWidth: true }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_ATC_RESET"); text: suiteBackend.uiText("BTN_RESET_MODULE"); enabled: suiteBackend.atcConfigured; onClicked: window.requestConfirm(suiteBackend.uiText("BTN_RESET_MODULE"), suiteBackend.uiText("MSG_CONFIRM_RESET_MODULE"), function() { suiteBackend.resetAtc() }, suiteBackend.uiText("BTN_RESET_MODULE")) }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_ATC_LOAD"); text: suiteBackend.uiText("BTN_LOAD_CONFIG"); enabled: suiteBackend.atcHasRobot; onClicked: atcLoadDialog.open() }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_ATC_SAVE"); text: suiteBackend.uiText("BTN_SAVE_CONFIG"); enabled: suiteBackend.atcHasRobot && suiteBackend.atcConfigured; onClicked: atcSaveDialog.open() }
                ComboBox {
                    ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_ROBOT")
                    id: atcRobotCombo
                    Layout.preferredWidth: 190
                    model: suiteBackend.atcRobotOptions
                    textRole: "label"
                    valueRole: "id"
                    Component.onCompleted: currentIndex = indexOfValue(suiteBackend.atcSelectedRobotId)
                    Connections {
                        target: suiteBackend
                        function onAtcChanged() {
                            var idx = atcRobotCombo.indexOfValue(suiteBackend.atcSelectedRobotId)
                            if (idx !== atcRobotCombo.currentIndex) atcRobotCombo.currentIndex = idx
                        }
                    }
                    onActivated: suiteBackend.selectAtcRobot(currentValue)
                }
            }

            Text { text: suiteBackend.atcLoadError; color: "#ee6b80"; font.pixelSize: window.fs(10); visible: text.length > 0; Layout.fillWidth: true; wrapMode: Text.WordWrap }

            ColumnLayout {
                visible: !suiteBackend.atcConfigured
                Layout.alignment: Qt.AlignHCenter
                Layout.topMargin: 40
                spacing: 8
                Text { text: suiteBackend.uiText("LBL_NO_MODULE_ASSIGNED").replace("{machine}", "ATC"); color: window.textPrimary; font.bold: true; Layout.alignment: Qt.AlignHCenter }
                Text { text: suiteBackend.uiText("LBL_ATC_EMPTY_DESC"); color: window.muted; wrapMode: Text.WordWrap; Layout.preferredWidth: 320; horizontalAlignment: Text.AlignHCenter }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_ATC_ENABLE"); text: suiteBackend.uiText("BTN_ENABLE_MODULE").replace("{machine}", "ATC"); enabled: suiteBackend.atcHasRobot; onClicked: suiteBackend.enableAtc(); Layout.alignment: Qt.AlignHCenter }
            }

            RowLayout {
                visible: suiteBackend.atcConfigured
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 10

                Flickable {
                    Layout.preferredWidth: contentLoader.width * 0.55
                    Layout.fillHeight: true
                    contentWidth: width
                    contentHeight: atcLeftColumn.implicitHeight
                    clip: true
                    ColumnLayout {
                        id: atcLeftColumn
                        width: parent.width
                        spacing: 10

                        RowLayout {
                            Layout.fillWidth: true
                            Item { Layout.fillWidth: true }
                            Button {
                                ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_ATC_REMOVE")
                                id: atcRemoveButton
                                text: suiteBackend.uiText("BTN_REMOVE_MODULE")
                                contentItem: Text { text: atcRemoveButton.text; color: "#f43f5e" }
                                onClicked: window.requestConfirm(suiteBackend.uiText("BTN_REMOVE_MODULE"), suiteBackend.uiText("MSG_CONFIRM_REMOVE_MODULE"), function() { suiteBackend.disableAtc() }, suiteBackend.uiText("BTN_REMOVE_MODULE"))
                            }
                        }

                        RowLayout {
                            spacing: 6
                            Repeater {
                                model: suiteBackend.atcTypeOptions
                                delegate: Button {
                                    required property var modelData
                                    text: suiteBackend.uiText(modelData.labelKey)
                                    checkable: true
                                    checked: suiteBackend.atcType === modelData.key
                                    onClicked: suiteBackend.setAtcType(modelData.key)
                                    ToolTip.visible: hovered
                                    ToolTip.text: suiteBackend.uiText(modelData.key === "revolver" ? "TIP_MOD_ATC_REVOLVER" : modelData.key === "horizontal_panel" ? "TIP_MOD_ATC_HORIZONTAL" : "TIP_MOD_ATC_VERTICAL")
                                }
                            }
                        }

                        Card {
                            visible: suiteBackend.atcIsPanel
                            Layout.fillWidth: true
                            Layout.preferredHeight: 70
                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 10
                                spacing: 4
                                Text { text: suiteBackend.uiText("LBL_PANEL_GRID_LAYOUT"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(11) }
                                ComboBox {
                                    ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_ATC_GRID")
                                    Layout.preferredWidth: 120
                                    model: suiteBackend.atcPanelGridOptions
                                    currentIndex: suiteBackend.atcPanelGridOptions.indexOf(suiteBackend.atcPanelGrid)
                                    onActivated: suiteBackend.setAtcPanelGrid(currentText)
                                }
                            }
                        }

                        Card {
                            visible: !suiteBackend.atcIsPanel
                            Layout.fillWidth: true
                            Layout.preferredHeight: atcRevolverColumn.implicitHeight + 20
                            ColumnLayout {
                                id: atcRevolverColumn
                                anchors.fill: parent
                                anchors.margins: 10
                                spacing: 6
                                Text { text: suiteBackend.uiText("LBL_REVOLVER_CAPACITY"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(11) }
                                SpinBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_ATC_CAPACITY"); from: 1; to: 16; value: suiteBackend.atcRevolverSlots; editable: true; Layout.preferredWidth: 110; onValueModified: suiteBackend.setAtcRevolverSlots(value) }
                                RowLayout {
                                    Text { text: suiteBackend.uiText("LBL_BASE_PICKUP_POS"); color: window.muted; font.pixelSize: window.fs(10); Layout.fillWidth: true }
                                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_ATC_POSE"); text: suiteBackend.uiText("BTN_EDIT_POS"); checkable: true; checked: suiteBackend.atcBaseEditing; onClicked: suiteBackend.toggleAtcBasePos() }
                                }
                                AtcPosFields { visible: suiteBackend.atcBaseEditing; fields: suiteBackend.atcBasePos; slotKey: "revolver" }
                            }
                        }

                        Text { text: suiteBackend.uiText("LBL_TOOL_ASSIGNMENTS"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(11) }
                        Repeater {
                            model: suiteBackend.atcSlotsData
                            delegate: Card {
                                required property var modelData
                                Layout.fillWidth: true
                                Layout.preferredHeight: atcSlotColumn.implicitHeight + 16
                                ColumnLayout {
                                    id: atcSlotColumn
                                    anchors.fill: parent
                                    anchors.margins: 8
                                    spacing: 4
                                    RowLayout {
                                        Text { text: modelData.slot + 1; color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 20 }
                                        ComboBox {
                                            ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_ATC_TOOL")
                                            Layout.fillWidth: true
                                            model: suiteBackend.atcToolOptions
                                            currentIndex: modelData.toolIndex
                                            onActivated: suiteBackend.setAtcTool(modelData.slot, currentText)
                                        }
                                        Button {
                                            ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_MOD_ATC_SLOT_POSE")
                                            visible: modelData.showPosButton
                                            text: suiteBackend.uiText("BTN_EDIT_POS")
                                            checkable: true
                                            checked: modelData.editing
                                            onClicked: suiteBackend.toggleAtcSlotPos(modelData.slot)
                                        }
                                    }
                                    AtcPosFields { visible: modelData.editing; fields: modelData.pos; slotKey: String(modelData.slot) }
                                }
                            }
                        }
                        Item { Layout.preferredHeight: 12 }
                    }
                }

                Card {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Loader {
                        anchors.fill: parent
                        anchors.margins: 8
                        sourceComponent: atcGraphicsComponent
                    }
                }
            }
        }
    }

    // Real MJPEG-fed camera grid - mirrors the former cameras panel's
    // CamerasPanel/CameraCard 1:1 (real metadata + live feed + PTZ +
    // USB/RTSP discovery, not a placeholder). Each card's own live frame
    // comes from CameraFrameProvider (qt_suite.py) via
    // `image://cameraFrames/<id>/<frameVersion>` - see
    // suiteBackend.cameraFrameVersions's own docstring for why that (and
    // the status badge) is deliberately a SEPARATE, fast-refreshing
    // property from the rest of this card's own config fields.
    Component {
        id: cameraCardComponent
        Card {
            id: camCard
            required property var modelData
            property var frameInfo: {
                var list = suiteBackend.cameraFrameVersions
                for (var i = 0; i < list.length; i++) {
                    if (list[i].id === camCard.modelData.id) return list[i]
                }
                return {version: 0, placeholderText: "", placeholderColor: "#4a5563", statusText: "", statusColor: "#8a97a6"}
            }
            Layout.fillWidth: true
            Layout.preferredHeight: camColumn.implicitHeight + 20
            ColumnLayout {
                id: camColumn
                anchors.fill: parent
                anchors.margins: 10
                spacing: 6

                RowLayout {
                    Text { text: suiteBackend.uiText("LBL_CAM") + " " + camCard.modelData.id; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(12); Layout.fillWidth: true }
                    Text { text: camCard.frameInfo.statusText; color: camCard.frameInfo.statusColor; font.pixelSize: window.fs(9); font.bold: true }
                }

                Item {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 140
                    Image {
                        id: videoImage
                        anchors.fill: parent
                        visible: camCard.frameInfo.placeholderText === "" && camCard.frameInfo.version > 0
                        fillMode: Image.PreserveAspectFit
                        cache: false
                        asynchronous: true
                        source: camCard.frameInfo.version > 0 ? ("image://cameraFrames/" + camCard.modelData.id + "/" + camCard.frameInfo.version) : ""
                    }
                    Rectangle {
                        anchors.fill: parent
                        visible: !videoImage.visible
                        color: "#0a0f14"
                        border.width: 1
                        border.color: "#1a2530"
                        Text {
                            anchors.centerIn: parent
                            text: camCard.frameInfo.placeholderText
                            color: camCard.frameInfo.placeholderColor
                            font.bold: true
                            font.pixelSize: window.fs(11)
                        }
                    }
                }

                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PTZ");
                    id: ptzToggleBtn
                    visible: camCard.modelData.isIp
                    text: suiteBackend.uiText("BTN_PTZ_TOGGLE")
                    checkable: true
                    Layout.fillWidth: true
                }
                RowLayout {
                    visible: ptzToggleBtn.checked && camCard.modelData.isIp
                    spacing: 3
                    Repeater {
                        model: [
                            {label: "◀", pan: -60, tilt: 0, zoom: 0},
                            {label: "▲", pan: 0, tilt: 60, zoom: 0},
                            {label: "▼", pan: 0, tilt: -60, zoom: 0},
                            {label: "▶", pan: 60, tilt: 0, zoom: 0},
                            {label: "+", pan: 0, tilt: 0, zoom: 60},
                            {label: "−", pan: 0, tilt: 0, zoom: -60}
                        ]
                        delegate: Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PTZMOVE");
                            required property var modelData
                            text: modelData.label
                            Layout.fillWidth: true
                            property int heldCamera: -1
                            onPressed: { heldCamera = camCard.modelData.id; suiteBackend.sendCameraPtz(heldCamera, modelData.pan, modelData.tilt, modelData.zoom) }
                            onReleased: suiteBackend.stopCameraPtz(heldCamera)
                            onCanceled: suiteBackend.stopCameraPtz(heldCamera)
                            onVisibleChanged: if (!visible && heldCamera >= 0) suiteBackend.stopCameraPtz(heldCamera)
                            Component.onDestruction: if (heldCamera >= 0) suiteBackend.stopCameraPtz(heldCamera)
                        }
                    }
                }
                Text {
                    readonly property string message: suiteBackend.cameraPtzErrors[String(camCard.modelData.id)] || ""
                    visible: ptzToggleBtn.checked && message.length > 0
                    text: message
                    color: "#ef4444"
                    font.pixelSize: window.fs(8)
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }

                ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CV_TYPE");
                    Layout.fillWidth: true
                    model: camCard.modelData.typeOptions
                    currentIndex: camCard.modelData.typeIndex
                    onActivated: suiteBackend.setCameraType(camCard.modelData.id, currentText)
                }

                RowLayout {
                    Text { text: suiteBackend.uiText("LBL_ASSIGNED_ROBOT"); color: window.muted; font.pixelSize: window.fs(9) }
                    ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CM_ROBOT");
                        Layout.fillWidth: true
                        model: suiteBackend.cameraRobotOptions
                        textRole: "label"
                        valueRole: "id"
                        Component.onCompleted: currentIndex = indexOfValue(camCard.modelData.assignedRobotId)
                        onActivated: suiteBackend.setCameraAssignedRobot(camCard.modelData.id, currentValue)
                    }
                }

                RowLayout {
                    spacing: 4
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CM_USB"); text: suiteBackend.uiText("BTN_SOURCE_USB"); checkable: true; checked: !camCard.modelData.isIp; Layout.fillWidth: true; onClicked: suiteBackend.setCameraSourceType(camCard.modelData.id, "usb") }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CM_IP"); text: suiteBackend.uiText("BTN_SOURCE_IP"); checkable: true; checked: camCard.modelData.isIp; Layout.fillWidth: true; onClicked: suiteBackend.setCameraSourceType(camCard.modelData.id, "ip") }
                }

                ColumnLayout {
                    visible: !camCard.modelData.isIp
                    Layout.fillWidth: true
                    spacing: 3
                    Text { text: suiteBackend.uiText("LBL_HARDWARE_SOURCE"); color: window.muted; font.pixelSize: window.fs(9) }
                    TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CM_DEVICE");
                        Layout.fillWidth: true
                        text: camCard.modelData.hardwareSource
                        placeholderText: "/dev/video0"
                        onEditingFinished: suiteBackend.setCameraField(camCard.modelData.id, "hardware_source", text)
                    }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CM_DISCOVER");
                        text: suiteBackend.uiText("BTN_DISCOVER_USB")
                        Layout.fillWidth: true
                        onClicked: suiteBackend.discoverUsbDevices(camCard.modelData.id)
                    }
                    ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CM_PICK");
                        Layout.fillWidth: true
                        visible: camCard.modelData.usbDevices.length > 0
                        model: camCard.modelData.usbDevices
                        textRole: "label"
                        valueRole: "value"
                        onActivated: suiteBackend.pickUsbDevice(camCard.modelData.id, currentValue)
                    }
                }

                ColumnLayout {
                    visible: camCard.modelData.isIp
                    Layout.fillWidth: true
                    spacing: 3
                    Text { text: suiteBackend.uiText("LBL_IP_HOST"); color: window.muted; font.pixelSize: window.fs(9) }
                    TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CM_HOST");
                        id: ipHostField
                        Layout.fillWidth: true
                        text: camCard.modelData.ipHost
                        placeholderText: "192.168.0.210"
                        onEditingFinished: suiteBackend.setCameraField(camCard.modelData.id, "ip_host", text)
                    }
                    RowLayout {
                        ColumnLayout {
                            Text { text: suiteBackend.uiText("LBL_RTSP_PORT"); color: window.muted; font.pixelSize: window.fs(9) }
                            SpinBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CM_RTSP");
                                id: rtspPortSpin
                                from: 1; to: 65535
                                value: camCard.modelData.rtspPort
                                editable: true
                                Layout.preferredWidth: 130
                                onValueModified: suiteBackend.setCameraField(camCard.modelData.id, "rtsp_port", value)
                            }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            Text { text: suiteBackend.uiText("LBL_RTSP_PATH"); color: window.muted; font.pixelSize: window.fs(9) }
                            TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CM_PATH");
                                Layout.fillWidth: true
                                text: camCard.modelData.rtspPath
                                placeholderText: "/11"
                                onEditingFinished: suiteBackend.setCameraField(camCard.modelData.id, "rtsp_path", text)
                            }
                        }
                    }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CM_FINDPATH");
                        text: suiteBackend.uiText("BTN_DISCOVER_RTSP")
                        Layout.fillWidth: true
                        onClicked: suiteBackend.discoverRtspPath(camCard.modelData.id, ipHostField.text, rtspPortSpin.value, ipUserField.text, ipPassField.text)
                    }
                    Repeater {
                        model: camCard.modelData.extraPaths
                        delegate: ColumnLayout {
                            required property var modelData
                            Layout.fillWidth: true
                            Text { text: modelData.label; color: window.muted; font.pixelSize: window.fs(9) }
                            TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CM_PATH");
                                Layout.fillWidth: true
                                text: modelData.value
                                onEditingFinished: suiteBackend.setCameraExtraPath(camCard.modelData.id, modelData.index, text)
                            }
                        }
                    }
                    RowLayout {
                        ColumnLayout {
                            Layout.fillWidth: true
                            Text { text: suiteBackend.uiText("LBL_IP_USERNAME"); color: window.muted; font.pixelSize: window.fs(9) }
                            TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CM_USER");
                                id: ipUserField
                                Layout.fillWidth: true
                                text: camCard.modelData.ipUsername
                                placeholderText: "admin"
                                onEditingFinished: suiteBackend.setCameraField(camCard.modelData.id, "ip_username", text)
                            }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            Text { text: suiteBackend.uiText("COMMON_PASSWORD"); color: window.muted; font.pixelSize: window.fs(9) }
                            TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CAMPASS");
                                id: ipPassField
                                Layout.fillWidth: true
                                echoMode: pwEye5.revealed ? TextInput.Normal : TextInput.Password
                                rightPadding: 44
                                EyeButton { id: pwEye5 }
                                text: camCard.modelData.ipPassword
                                onEditingFinished: suiteBackend.setCameraField(camCard.modelData.id, "ip_password", text)
                            }
                        }
                    }
                }

                Text {
                    visible: camCard.modelData.discoveryStatusText.length > 0
                    text: camCard.modelData.discoveryStatusText
                    color: camCard.modelData.discoveryStatusColor
                    font.pixelSize: window.fs(9)
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }

                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CV_CONNECT");
                    Layout.fillWidth: true
                    text: suiteBackend.uiText("BTN_TOGGLE_CONNECTION") + " (" + (camCard.modelData.connected ? suiteBackend.uiText("STATUS_CONNECTED") : suiteBackend.uiText("STATUS_DISCONNECTED")) + ")"
                    onClicked: suiteBackend.toggleCameraConnection(camCard.modelData.id)
                }

                RowLayout {
                    visible: camCard.modelData.connected
                    spacing: 4
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CV_PHOTO");
                        text: suiteBackend.uiText("BTN_CAMERA_SNAPSHOT")
                        Layout.fillWidth: true
                        onClicked: suiteBackend.takeCameraSnapshot(camCard.modelData.id)
                    }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CV_RECORD");
                        property bool recording: suiteBackend.cameraRecordingIds.indexOf(camCard.modelData.id) !== -1
                        text: recording ? suiteBackend.uiText("BTN_CAMERA_RECORD_STOP") : suiteBackend.uiText("BTN_CAMERA_RECORD_START")
                        Layout.fillWidth: true
                        onClicked: suiteBackend.toggleCameraRecording(camCard.modelData.id)
                    }
                }
                Text {
                    visible: suiteBackend.cameraCaptureError.length > 0
                    text: suiteBackend.cameraCaptureError
                    color: "#ef4444"
                    font.pixelSize: window.fs(8)
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }
            }
        }
    }

    Component {
        id: camerasComponent
        ColumnLayout {
            width: contentLoader.width
            height: contentLoader.height
            spacing: 10
            Text { text: suiteBackend.uiText("TAB_CAMERAS"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
            Flickable {
                Layout.fillWidth: true
                Layout.fillHeight: true
                contentWidth: width
                contentHeight: camGrid.implicitHeight
                clip: true
                GridLayout {
                    id: camGrid
                    width: parent.width
                    columns: 4
                    columnSpacing: 8
                    rowSpacing: 8
                    Repeater {
                        model: suiteBackend.camerasData
                        delegate: cameraCardComponent
                    }
                }
            }
        }
    }

    // Real Camera Media panel - QtQuick-mode counterpart to
    // the former CameraMediaPanel (Widgets mode), same
    // real browse/filter/play/delete capability, driven entirely by
    // SuiteQtBridge's cameraMedia* Properties/Slots.
    Component {
        id: cameraMediaComponent
        ColumnLayout {
            width: contentLoader.width
            height: contentLoader.height
            spacing: 10
            Component.onCompleted: suiteBackend.loadCameraMedia()

            RowLayout {
                Text { text: suiteBackend.uiText("CAMERA_MEDIA_TITLE"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16); Layout.fillWidth: true }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_GEN_REFRESH"); text: suiteBackend.uiText("CAMERA_MEDIA_REFRESH"); onClicked: suiteBackend.loadCameraMedia() }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 4
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CMV_ALL");
                    text: suiteBackend.uiText("CAMERA_MEDIA_ALL")
                    checkable: true
                    checked: suiteBackend.cameraMediaFilter === "all"
                    onClicked: suiteBackend.setCameraMediaFilter("all")
                }
                Repeater {
                    model: suiteBackend.cameraMediaCameraIds
                    delegate: Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CMV_ONE");
                        required property var modelData
                        text: suiteBackend.uiText("LBL_CAM") + " " + modelData
                        checkable: true
                        checked: suiteBackend.cameraMediaFilter === String(modelData)
                        onClicked: suiteBackend.setCameraMediaFilter(String(modelData))
                    }
                }
                Item { Layout.fillWidth: true }
            }

            RowLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 10

                Card {
                    Layout.preferredWidth: 260
                    Layout.fillHeight: true
                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 8
                        ScrollView {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            clip: true
                            ListView {
                                model: suiteBackend.cameraMediaItems
                                spacing: 2
                                delegate: Rectangle {
                                    required property var modelData
                                    width: ListView.view.width
                                    height: mediaItemText.implicitHeight + 10
                                    color: modelData.isSelected ? "#1a2530" : "transparent"
                                    Text {
                                        id: mediaItemText
                                        anchors.left: parent.left
                                        anchors.right: parent.right
                                        anchors.verticalCenter: parent.verticalCenter
                                        anchors.margins: 6
                                        text: modelData.label
                                        color: window.textPrimary
                                        font.pixelSize: window.fs(10)
                                        wrapMode: Text.WrapAnywhere
                                    }
                                    MouseArea { hoverEnabled: true; ToolTip.visible: containsMouse; ToolTip.delay: 600; ToolTip.text: suiteBackend.uiText("TIP_UI_CMV_ITEM");
                                        anchors.fill: parent
                                        onClicked: suiteBackend.selectCameraMediaItem(modelData.cameraId, modelData.kind, modelData.filename)
                                    }
                                    KeyTarget { objectName: "cameraMediaKey"; name: modelData.label; onActivated: suiteBackend.selectCameraMediaItem(modelData.cameraId, modelData.kind, modelData.filename) }
                                }
                            }
                        }
                    }
                }

                Card {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 6

                        Item {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            Image {
                                id: mediaViewer
                                anchors.fill: parent
                                visible: suiteBackend.cameraMediaImageSource !== ""
                                fillMode: Image.PreserveAspectFit
                                cache: false
                                asynchronous: true
                                source: suiteBackend.cameraMediaImageSource
                            }
                            Rectangle {
                                anchors.fill: parent
                                visible: !mediaViewer.visible
                                color: "#0a0f14"
                                border.width: 1
                                border.color: "#1a2530"
                                Text {
                                    anchors.centerIn: parent
                                    text: suiteBackend.uiText("CAMERA_MEDIA_SELECT_HINT")
                                    color: window.muted
                                    font.pixelSize: window.fs(11)
                                }
                            }
                        }

                        RowLayout {
                            visible: suiteBackend.cameraMediaHasSelection && suiteBackend.cameraMediaIsRecording
                            spacing: 6
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MEDIAPLAY");
                                text: suiteBackend.cameraMediaPlaying ? suiteBackend.uiText("COMMON_PAUSE") : suiteBackend.uiText("CAMERA_MEDIA_PLAY")
                                onClicked: suiteBackend.toggleCameraMediaPlay()
                            }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MEDIASTOP");
                                text: suiteBackend.uiText("CAMERA_MEDIA_STOP")
                                onClicked: suiteBackend.stopCameraMediaPlay()
                            }
                            Slider { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MJ_SEEK");
                                Layout.fillWidth: true
                                from: 0
                                to: Math.max(0, suiteBackend.cameraMediaFrameCount - 1)
                                value: suiteBackend.cameraMediaFrameIndex
                                onMoved: suiteBackend.seekCameraMediaFrame(Math.round(value))
                            }
                            Text {
                                text: (suiteBackend.cameraMediaFrameIndex + 1) + " / " + suiteBackend.cameraMediaFrameCount
                                color: window.muted
                                font.pixelSize: window.fs(9)
                            }
                        }

                        RowLayout {
                            visible: suiteBackend.cameraMediaHasSelection
                            Item { Layout.fillWidth: true }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CMV_DOWNLOAD");
                                objectName: "cameraMediaSaveButton"
                                text: suiteBackend.uiText("CAMERA_MEDIA_SAVE_AS")
                                onClicked: cameraMediaSaveDialog.open()
                            }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_CMV_DELETE");
                                text: suiteBackend.uiText("COMMON_DELETE")
                                onClicked: window.requestConfirm(suiteBackend.uiText("COMMON_DELETE"), suiteBackend.uiText("CAMERA_MEDIA_DELETE_CONFIRM"), function() { suiteBackend.deleteCameraMediaSelected() }, suiteBackend.uiText("COMMON_DELETE"))
                            }
                        }

                        Text {
                            visible: suiteBackend.cameraMediaError.length > 0
                            text: suiteBackend.cameraMediaError
                            color: "#ef4444"
                            font.pixelSize: window.fs(9)
                            wrapMode: Text.WordWrap
                            Layout.fillWidth: true
                        }
                    }
                }
            }

            FileDialog {
                options: FileDialog.DontUseNativeDialog
                popupType: Popup.Item
                id: cameraMediaSaveDialog
                title: suiteBackend.uiText("CAMERA_MEDIA_SAVE_AS")
                fileMode: FileDialog.SaveFile
                onAccepted: suiteBackend.saveCameraMedia(selectedFile.toString())
            }

        }
    }

    FileDialog {
        options: FileDialog.DontUseNativeDialog
        popupType: Popup.Item
        id: flasherBrowseDialog
        title: suiteBackend.uiText("BTN_BROWSE_BIN")
        fileMode: FileDialog.OpenFile
        nameFilters: ["Binary (*.bin)"]
        onAccepted: suiteBackend.browseFlasherFile(selectedFile.toString())
    }

    // Real CAN-OTA (and, for the Kinematic Brain, SPI-OTA) firmware
    // flasher - mirrors the former FlasherPanel 1:1 (mock
    // simulation client-side, a real hardware path for kinematicBrain/
    // controllerBoard). NOT an embed of the separate URTC-FLASHER app -
    // this panel's own real logic lives in can_ota.py, imported directly,
    // same as every other panel in this shell. Reused for both real nav
    // keys (`urtc_flasher`/`hydra_flasher`) via _FLASHER_TIERS in
    // qt_suite.py, same generic-over-nav-key shape as the Module Config
    // family.
    Component {
        id: flasherComponent
        Flickable {
            id: flasherFlick
            width: contentLoader.width
            height: contentLoader.height
            contentWidth: width
            contentHeight: flasherColumn.implicitHeight
            clip: true
            ColumnLayout {
                id: flasherColumn
                width: flasherFlick.width
                spacing: 10

                Text { text: suiteBackend.uiText("HEADING_FLASHER"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
                Text { text: suiteBackend.uiText("LBL_HARDWARE_TARGET_UNREACHABLE"); color: window.amber; visible: suiteBackend.flasherUnreachable; Layout.fillWidth: true; wrapMode: Text.WordWrap }

                Card {
                    Layout.fillWidth: true
                    Layout.preferredHeight: flasherTargetColumn.implicitHeight + 20
                    ColumnLayout {
                        id: flasherTargetColumn
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 6
                        RowLayout {
                            Text { text: suiteBackend.uiText("LBL_BOARD"); color: window.muted; font.pixelSize: window.fs(10) }
                            ComboBox {
                                ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_FLASH_BOARD")
                                id: flasherTierCombo
                                Layout.fillWidth: true
                                model: suiteBackend.flasherTierOptions
                                textRole: "label"
                                valueRole: "key"
                                Component.onCompleted: currentIndex = indexOfValue(suiteBackend.flasherTier)
                                Connections {
                                    target: suiteBackend
                                    function onFlasherChanged() {
                                        var idx = flasherTierCombo.indexOfValue(suiteBackend.flasherTier)
                                        if (idx !== flasherTierCombo.currentIndex) flasherTierCombo.currentIndex = idx
                                    }
                                }
                                onActivated: suiteBackend.selectFlasherTier(currentValue)
                            }
                        }
                        RowLayout {
                            visible: suiteBackend.flasherNeedsRobotSlot
                            Text { text: suiteBackend.uiText("LBL_ROBOT_SLOT"); color: window.muted; font.pixelSize: window.fs(10) }
                            ComboBox {
                                ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_FLASH_SLOT")
                                id: flasherRobotCombo
                                Layout.fillWidth: true
                                model: suiteBackend.flasherRobotOptions
                                textRole: "label"
                                valueRole: "id"
                                Component.onCompleted: currentIndex = indexOfValue(suiteBackend.flasherSelectedRobotId)
                                Connections {
                                    target: suiteBackend
                                    function onFlasherChanged() {
                                        var idx = flasherRobotCombo.indexOfValue(suiteBackend.flasherSelectedRobotId)
                                        if (idx !== flasherRobotCombo.currentIndex) flasherRobotCombo.currentIndex = idx
                                    }
                                }
                                onActivated: suiteBackend.selectFlasherRobot(currentValue)
                            }
                        }
                        Text { text: suiteBackend.flasherHopDescription; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        RowLayout {
                            Text { text: suiteBackend.flasherVersionLabel; color: window.textPrimary; font.pixelSize: window.fs(10); Layout.fillWidth: true }
                            Button {
                                ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_FLASH_QUERY")
                                text: suiteBackend.flasherQueryBusy ? "..." : suiteBackend.uiText("BTN_QUERY_VERSION")
                                enabled: !suiteBackend.flasherQueryBusy
                                onClicked: suiteBackend.flasherQueryVersion()
                            }
                        }
                    }
                }

                Card {
                    Layout.fillWidth: true
                    Layout.preferredHeight: flasherFileColumn.implicitHeight + 20
                    ColumnLayout {
                        id: flasherFileColumn
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_FIRMWARE_FILE"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(11) }
                        RowLayout {
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_FLASH_BROWSE"); text: suiteBackend.uiText("BTN_BROWSE_BIN"); Layout.fillWidth: true; onClicked: flasherBrowseDialog.open() }
                            Button {
                                ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_FLASH_GITHUB")
                                visible: suiteBackend.flasherGithubAvailable
                                text: suiteBackend.flasherGithubBusy ? "..." : suiteBackend.flasherGithubButtonLabel
                                enabled: !suiteBackend.flasherGithubBusy
                                Layout.fillWidth: true
                                onClicked: suiteBackend.fetchFlasherGithub()
                            }
                        }
                        Text { text: suiteBackend.flasherFileInfo; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); wrapMode: Text.WrapAnywhere; Layout.fillWidth: true }
                        ColumnLayout {
                            visible: suiteBackend.flasherGithubAssets.length > 0
                            Layout.fillWidth: true
                            Layout.maximumHeight: 120
                            spacing: 2
                            Repeater {
                                model: suiteBackend.flasherGithubAssets
                                delegate: Text {
                                    required property var modelData
                                    Layout.fillWidth: true
                                    text: modelData.label
                                    color: window.textPrimary
                                    font.pixelSize: window.fs(9)
                                    MouseArea { hoverEnabled: true; ToolTip.visible: containsMouse; ToolTip.delay: 600; ToolTip.text: suiteBackend.uiText("TIP_UI_GHASSET"); anchors.fill: parent; onClicked: suiteBackend.useFlasherGithubAsset(modelData.index) }
                                    KeyTarget { objectName: "githubAssetKey"; name: modelData.label; onActivated: suiteBackend.useFlasherGithubAsset(modelData.index) }
                                }
                            }
                        }
                        RowLayout {
                            spacing: 16
                            // A plain, text-less CheckBox + an independent sibling
                            // Text, rather than CheckBox's own `text`/`contentItem` -
                            // the Basic style's own default label color barely shows
                            // against this app's dark background, and a partial
                            // `contentItem` override left the real indicator glyph
                            // overlapping the label (a real, confirmed bug caught by
                            // this control's own on-screen screenshot - two
                            // independent RowLayout siblings sidesteps the whole
                            // indicator/contentItem layout interaction instead).
                            RowLayout {
                                spacing: 6
                                CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_FLASH_DOWNGRADE"); id: allowDowngradeCheck; checked: suiteBackend.flasherAllowDowngrade; onToggled: suiteBackend.setFlasherAllowDowngrade(checked) }
                                Text {
                                    text: suiteBackend.uiText("LBL_ALLOW_DOWNGRADE")
                                    color: window.muted
                                    MouseArea { hoverEnabled: true; ToolTip.visible: containsMouse; ToolTip.delay: 600; ToolTip.text: suiteBackend.uiText("TIP_UI_DOWNGRADE"); anchors.fill: parent; onClicked: suiteBackend.setFlasherAllowDowngrade(!suiteBackend.flasherAllowDowngrade) }
                                }
                            }
                            RowLayout {
                                spacing: 6
                                CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_FLASH_ERASE"); id: eraseFramCheck; enabled: suiteBackend.flasherEraseFramEnabled; checked: suiteBackend.flasherEraseFram; onToggled: suiteBackend.setFlasherEraseFram(checked) }
                                Text {
                                    text: suiteBackend.uiText("LBL_ERASE_FRAM")
                                    color: window.muted
                                    MouseArea { hoverEnabled: true; ToolTip.visible: containsMouse; ToolTip.delay: 600; ToolTip.text: suiteBackend.uiText("TIP_UI_ERASEFRAM"); anchors.fill: parent; onClicked: if (suiteBackend.flasherEraseFramEnabled) suiteBackend.setFlasherEraseFram(!suiteBackend.flasherEraseFram) }
                                }
                            }
                            // The F-RAM of the kinematic brain: offered only when the version query said the server and the bridge have the operations on.
                            ColumnLayout {
                                objectName: "flasherFramPanel"
                                visible: suiteBackend.flasherFramVisible
                                Layout.fillWidth: true
                                spacing: 6
                                Text { text: suiteBackend.uiText("TITLE_FRAMOP"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                                Text { visible: suiteBackend.flasherFramNote !== ""; text: suiteBackend.flasherFramNote; color: window.amber; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                RowLayout {
                                    spacing: 8
                                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_FR_SELFTEST");
                                        objectName: "flasherFramSelfTest"
                                        text: suiteBackend.uiText("BTN_FRAMOP_SELFTEST")
                                        enabled: suiteBackend.flasherFramReady
                                        onClicked: suiteBackend.flasherFramSelfTest()
                                    }
                                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_FR_ERASE");
                                        objectName: "flasherFramErase"
                                        text: suiteBackend.uiText("BTN_FRAMOP_ERASE")
                                        enabled: suiteBackend.flasherFramReady
                                        onClicked: { framEraseWordField.text = ""; framEraseDialog.open() }
                                    }
                                }
                                Text { visible: suiteBackend.flasherFramResult !== ""; text: suiteBackend.flasherFramResult; color: window.muted; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            }
                        }
                    }
                }

                Button {
                    ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_FLASH_FLASH")
                    Layout.fillWidth: true
                    text: suiteBackend.uiText("BTN_FLASH_NOW")
                    enabled: suiteBackend.flasherCanFlash
                    onClicked: window.requestConfirm(suiteBackend.uiText("BTN_FLASH_NOW"), suiteBackend.flasherConfirmMessage, function() { suiteBackend.startFlasherFlash() })
                }
                Text { text: suiteBackend.flasherProgressLabel; color: window.muted; font.pixelSize: window.fs(10); visible: text.length > 0 }
                ProgressBar { Layout.fillWidth: true; from: 0; to: 100; value: suiteBackend.flasherProgressPercent }

                Text { text: suiteBackend.uiText("LBL_LOG_TITLE"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(11) }
                Card {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 160
                    Flickable {
                        id: flasherLogFlick
                        anchors.fill: parent
                        anchors.margins: 8
                        contentWidth: width
                        contentHeight: flasherLogColumn.implicitHeight
                        clip: true
                        onContentHeightChanged: contentY = Math.max(0, contentHeight - height)
                        ColumnLayout {
                            id: flasherLogColumn
                            width: flasherLogFlick.width
                            spacing: 1
                            Repeater {
                                model: suiteBackend.flasherLog
                                delegate: Text {
                                    required property var modelData
                                    Layout.fillWidth: true
                                    text: modelData.text
                                    color: modelData.level === "error" ? "#fb7185" : (modelData.level === "ok" ? "#34d399" : "#94a3b8")
                                    font.family: "Cascadia Mono"
                                    font.pixelSize: window.fs(9)
                                    wrapMode: Text.WrapAnywhere
                                }
                            }
                        }
                    }
                }
                Item { Layout.preferredHeight: 12 }
            }
        }
    }

    ColorDialog {
        options: ColorDialog.DontUseNativeDialog
        popupType: Popup.Item
        id: testerColorDialog
        title: suiteBackend.uiText("LBL_STATUS_LED")
        onAccepted: suiteBackend.setTesterStatusColor(selectedColor.toString())
    }

    // Real CAN-OTA runtime diagnostics - mirrors the former tester panel's
    // TesterPanel 1:1: global LED/OLED/F-RAM controls, per-tool
    // telemetry, safe self-test, raw CAN bus monitor. Deliberately
    // duplicates flasherComponent's own target-selection block rather
    // than sharing it, matching that file's own header on why (STUDIO's
    // own Tester.tsx/Flasher.tsx do the same real duplication). Reused
    // for both real nav keys (`urtc_tester`/`hydra_tester`) via
    // _TESTER_TIERS in qt_suite.py.
    Component {
        id: testerComponent
        Flickable {
            id: testerFlick
            width: contentLoader.width
            height: contentLoader.height
            contentWidth: width
            contentHeight: testerColumn.implicitHeight
            clip: true
            ColumnLayout {
                id: testerColumn
                width: testerFlick.width
                spacing: 10

                Text { text: suiteBackend.uiText("HEADING_TESTER"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
                Text { text: suiteBackend.uiText("LBL_TESTER_SIMULATED_NOTE"); color: window.amber; visible: suiteBackend.testerSimulatedNoteVisible; Layout.fillWidth: true; wrapMode: Text.WordWrap }

                Card {
                    Layout.fillWidth: true
                    Layout.preferredHeight: testerTargetColumn.implicitHeight + 20
                    ColumnLayout {
                        id: testerTargetColumn
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 6
                        RowLayout {
                            Text { text: suiteBackend.uiText("LBL_BOARD"); color: window.muted; font.pixelSize: window.fs(10) }
                            ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TS_TIER");
                                id: testerTierCombo
                                Layout.fillWidth: true
                                model: suiteBackend.testerTierOptions
                                textRole: "label"
                                valueRole: "key"
                                Component.onCompleted: currentIndex = indexOfValue(suiteBackend.testerTier)
                                Connections {
                                    target: suiteBackend
                                    function onTesterChanged() {
                                        var idx = testerTierCombo.indexOfValue(suiteBackend.testerTier)
                                        if (idx !== testerTierCombo.currentIndex) testerTierCombo.currentIndex = idx
                                    }
                                }
                                onActivated: suiteBackend.selectTesterTier(currentValue)
                            }
                        }
                        RowLayout {
                            visible: suiteBackend.testerNeedsRobotSlot
                            Text { text: suiteBackend.uiText("LBL_ROBOT_SLOT"); color: window.muted; font.pixelSize: window.fs(10) }
                            ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TS_SLOT");
                                id: testerRobotCombo
                                Layout.fillWidth: true
                                model: suiteBackend.testerRobotOptions
                                textRole: "label"
                                valueRole: "id"
                                Component.onCompleted: currentIndex = indexOfValue(suiteBackend.testerSelectedRobotId)
                                Connections {
                                    target: suiteBackend
                                    function onTesterChanged() {
                                        var idx = testerRobotCombo.indexOfValue(suiteBackend.testerSelectedRobotId)
                                        if (idx !== testerRobotCombo.currentIndex) testerRobotCombo.currentIndex = idx
                                    }
                                }
                                onActivated: suiteBackend.selectTesterRobot(currentValue)
                            }
                        }
                        Text { text: suiteBackend.testerHopDescription; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        RowLayout {
                            Text { text: suiteBackend.testerVersionLabel; color: window.textPrimary; font.pixelSize: window.fs(10); Layout.fillWidth: true }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TS_VERSION"); text: suiteBackend.uiText("BTN_QUERY_VERSION"); enabled: suiteBackend.testerQueryEnabled; onClicked: suiteBackend.testerQueryVersion() }
                        }
                    }
                }

                Card {
                    visible: suiteBackend.testerShowGlobal
                    Layout.fillWidth: true
                    Layout.preferredHeight: testerGlobalColumn.implicitHeight + 20
                    ColumnLayout {
                        id: testerGlobalColumn
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_GLOBAL_CONTROLS"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(11) }
                        RowLayout {
                            Text { text: suiteBackend.uiText("LBL_STATUS_LED"); color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 100 }
                            Rectangle {
                                width: 60; height: 26; radius: 4
                                color: suiteBackend.testerStatusColor
                                border.width: 1; border.color: window.panelBorder
                                MouseArea { hoverEnabled: true; ToolTip.visible: containsMouse; ToolTip.delay: 600; ToolTip.text: suiteBackend.uiText("TIP_UI_TS_LED"); anchors.fill: parent; onClicked: { testerColorDialog.selectedColor = suiteBackend.testerStatusColor; testerColorDialog.open() } }
                                KeyTarget { objectName: "testerStatusLedKey"; name: suiteBackend.uiText("LBL_STATUS_LED"); onActivated: { testerColorDialog.selectedColor = suiteBackend.testerStatusColor; testerColorDialog.open() } }
                            }
                        }
                        RowLayout {
                            Text { text: suiteBackend.uiText("LBL_RING_LED"); color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 100 }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TS_RING"); text: suiteBackend.testerRingOn ? suiteBackend.uiText("LBL_ON") : suiteBackend.uiText("LBL_OFF"); onClicked: suiteBackend.toggleTesterRing() }
                        }
                        RowLayout {
                            Text { text: suiteBackend.uiText("LBL_OLED_MODE"); color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 100 }
                            ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TS_OLED");
                                Layout.preferredWidth: 140
                                model: [suiteBackend.uiText("LBL_OLED_STANDARD"), suiteBackend.uiText("LBL_OLED_NIGHT"), suiteBackend.uiText("LBL_OLED_OFF")]
                                property var modes: ["standard", "night", "off"]
                                currentIndex: modes.indexOf(suiteBackend.testerOledMode)
                                onActivated: suiteBackend.setTesterOledMode(modes[currentIndex])
                            }
                        }
                        Text { text: suiteBackend.testerExpansionLabel; color: window.muted; font.pixelSize: window.fs(9); visible: text.length > 0 }
                    }
                }

                Card {
                    visible: suiteBackend.testerShowFram
                    Layout.fillWidth: true
                    Layout.preferredHeight: testerFramColumn.implicitHeight + 20
                    ColumnLayout {
                        id: testerFramColumn
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 6
                        Text { text: suiteBackend.uiText("LBL_FRAM"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(11) }
                        Text { text: suiteBackend.testerFramStateLabel; color: window.textPrimary; font.pixelSize: window.fs(10) }
                        RowLayout {
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TS_FRAM_QUERY"); text: suiteBackend.uiText("BTN_FRAM_QUERY"); onClicked: suiteBackend.testerFramQuery() }
                            Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TS_FRAM_ERASE"); text: suiteBackend.uiText("BTN_FRAM_ERASE"); onClicked: suiteBackend.testerFramErase() }
                        }
                    }
                }

                Card {
                    visible: suiteBackend.testerShowTelemetry
                    Layout.fillWidth: true
                    Layout.preferredHeight: testerTelemetryColumn.implicitHeight + 20
                    ColumnLayout {
                        id: testerTelemetryColumn
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 4
                        Text { text: suiteBackend.testerTelemetryTitle; color: window.cyan; font.bold: true; font.pixelSize: window.fs(11) }
                        Text { text: suiteBackend.testerTelemetryLabel; color: window.muted; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    }
                }

                Text { text: suiteBackend.uiText("LBL_SELF_TEST"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(11) }
                RowLayout {
                    // Explicit, not left implicit - see the ecosystem
                    // services card's own comment above for why a wrapped
                    // sibling Text needs its RowLayout height bound to its
                    // own real implicitHeight instead of left to the row's
                    // un-wrapped default. This note text is long enough to
                    // wrap at this row's own width, and was spilling down
                    // over the button next to it.
                    Layout.preferredHeight: Math.max(selfTestNoteText.implicitHeight, selfTestButton.implicitHeight)
                    Text { id: selfTestNoteText; text: suiteBackend.uiText("LBL_SELF_TEST_NOTE"); color: window.muted; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TS_SELFTEST");
                        id: selfTestButton
                        text: suiteBackend.testerTesting ? "..." : suiteBackend.uiText("BTN_RUN_SELF_TEST")
                        enabled: suiteBackend.testerQueryEnabled && !suiteBackend.testerTesting
                        onClicked: suiteBackend.runTesterSelfTest()
                    }
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 2
                    Repeater {
                        model: suiteBackend.testerSelfTestSteps
                        delegate: Text {
                            required property var modelData
                            text: (modelData.passed ? "✅ " : "❌ ") + modelData.label
                            color: modelData.passed ? "#34d399" : "#fb7185"
                            font.pixelSize: window.fs(10)
                        }
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    Text { text: suiteBackend.uiText("LBL_BUS_MONITOR"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(11); Layout.fillWidth: true }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TS_MONITOR");
                        text: suiteBackend.testerMonitorRunning ? suiteBackend.uiText("BTN_MONITOR_STOP") : suiteBackend.uiText("BTN_MONITOR_START")
                        enabled: suiteBackend.testerQueryEnabled || suiteBackend.testerMonitorRunning
                        onClicked: suiteBackend.toggleTesterMonitor()
                    }
                }
                Card {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 180
                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 8
                        spacing: 4
                        RowLayout {
                            Text { text: suiteBackend.uiText("COMMON_TIME"); color: window.muted; font.pixelSize: window.fs(9); Layout.preferredWidth: 80 }
                            Text { text: suiteBackend.uiText("LBL_COL_ID"); color: window.muted; font.pixelSize: window.fs(9); Layout.preferredWidth: 70 }
                            Text { text: "DLC"; color: window.muted; font.pixelSize: window.fs(9); Layout.preferredWidth: 40 }
                            Text { text: suiteBackend.uiText("LBL_COL_DATA"); color: window.muted; font.pixelSize: window.fs(9); Layout.fillWidth: true }
                        }
                        Flickable {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            contentWidth: width
                            contentHeight: testerFramesColumn.implicitHeight
                            clip: true
                            ColumnLayout {
                                id: testerFramesColumn
                                width: parent.width
                                spacing: 1
                                Repeater {
                                    model: suiteBackend.testerFrames
                                    delegate: RowLayout {
                                        required property var modelData
                                        Text { textFormat: Text.PlainText; text: modelData.time; color: window.textPrimary; font.family: "Cascadia Mono"; font.pixelSize: window.fs(9); Layout.preferredWidth: 80 }
                                        Text { text: modelData.id; color: "#38bdf8"; font.family: "Cascadia Mono"; font.pixelSize: window.fs(9); Layout.preferredWidth: 70 }
                                        Text { text: modelData.dlc; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(9); Layout.preferredWidth: 40 }
                                        Text { text: modelData.data; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(9); Layout.fillWidth: true }
                                    }
                                }
                            }
                        }
                    }
                }
                Item { Layout.preferredHeight: 12 }
            }
        }
    }

    // Real live 3D robot viewport - orbit camera (left-drag rotate, wheel
    // zoom, right/middle-drag pan), any of the 24 real STL-backed models
    // plus the primitive-built "Generic" fallback, matching
    // the former ViewportPanel/RobotViewport 1:1. The one
    // real 3D panel in this whole shell - see
    // render/viewport.py's own OffscreenRobotRenderer for why this is a
    // genuinely separate QOpenGLContext/FBO rather than Qt Quick 3D or
    // QQuickFramebufferObject (both would force this app's whole Quick
    // backend off Windows' own real default, Direct3D11). Reuses the
    // SAME real robot selection Robot Control/Trajectory already share -
    // no separate combo box here, matching the classic panel's own real
    // behavior (it also just follows whichever robot is selected
    // elsewhere, via set_selected_robot()).
    Component {
        id: viewportComponent
        ColumnLayout {
            width: contentLoader.width
            height: contentLoader.height
            spacing: 8
            Text { text: suiteBackend.uiText("HEADING_VIEWPORT"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }

            Item {
                id: viewportArea
                Layout.fillWidth: true
                Layout.fillHeight: true

                Image {
                    id: viewportImage
                    anchors.fill: parent
                    visible: suiteBackend.viewportHasRobot && suiteBackend.viewportSupported
                    fillMode: Image.Stretch
                    cache: false
                    asynchronous: true
                    source: visible ? ("image://viewportFrame/" + suiteBackend.viewportFrameVersion) : ""

                    MouseArea { hoverEnabled: true; ToolTip.visible: containsMouse; ToolTip.delay: 600; ToolTip.text: suiteBackend.uiText("TIP_UI_3DNAV");
                        anchors.fill: parent
                        acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
                        property real lastX: 0
                        property real lastY: 0
                        onPressed: function(mouse) { lastX = mouse.x; lastY = mouse.y }
                        onPositionChanged: function(mouse) {
                            var dx = mouse.x - lastX
                            var dy = mouse.y - lastY
                            lastX = mouse.x
                            lastY = mouse.y
                            if (mouse.buttons & Qt.LeftButton) {
                                suiteBackend.viewportOrbit(dx, dy)
                            } else if (mouse.buttons & (Qt.RightButton | Qt.MiddleButton)) {
                                suiteBackend.viewportPan(dx, dy)
                            }
                        }
                        onWheel: function(wheel) {
                            suiteBackend.viewportZoom(wheel.angleDelta.y > 0 ? 0.9 : 1.1)
                        }
                    }
                }

                Rectangle {
                    anchors.fill: parent
                    visible: !viewportImage.visible
                    color: "#0a0f14"
                    border.width: 1
                    border.color: "#1a2530"
                    Text {
                        // anchors.fill + margins, not anchors.centerIn plus
                        // an arithmetic `width: parent.width - 40` - the
                        // exact same real pattern found (and confirmed
                        // broken with a real on-screen check, not just a
                        // theory) in HYDRA-UMC-EDITOR-URDF's own structurally
                        // identical viewport-unavailable message: that
                        // expression can freeze at whatever width its parent
                        // happened to have at component-completion and never
                        // re-evaluate afterward, wrapping this message one
                        // word per line in a sliver a few pixels wide.
                        // Anchoring directly to the real, continuously
                        // -updated parent geometry doesn't have that failure
                        // mode.
                        anchors.fill: parent
                        anchors.margins: 20
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                        wrapMode: Text.WordWrap
                        text: suiteBackend.viewportUnsupportedMessage
                        color: window.muted
                    }
                }

                onWidthChanged: if (viewportImage.visible) suiteBackend.viewportResize(width, height)
                onHeightChanged: if (viewportImage.visible) suiteBackend.viewportResize(width, height)
            }

            Text { text: suiteBackend.uiText("HINT_CONTROLS"); color: "#4a5563"; font.pixelSize: window.fs(10) }
        }
    }

    // A small line chart drawn on a Canvas: one polyline per series (a null value leaves a gap), scaled to
    // 0..maxValue, or to the largest value when maxValue is 0.
    component LineChart: Canvas {
        id: chart
        property var seriesList: []
        property var colors: []
        property var dashed: []
        property real maxValue: 0
        property string unit: ""
        onSeriesListChanged: requestPaint()
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onPaint: {
            var ctx = getContext("2d")
            ctx.reset()
            ctx.fillStyle = "#0d1117"
            ctx.fillRect(0, 0, width, height)
            var top = maxValue
            if (top <= 0) {
                top = 1
                for (var s0 = 0; s0 < seriesList.length; s0++)
                    for (var i0 = 0; i0 < seriesList[s0].length; i0++)
                        if (seriesList[s0][i0] !== null && seriesList[s0][i0] > top) top = seriesList[s0][i0]
            }
            ctx.strokeStyle = "#1e293b"
            ctx.lineWidth = 1
            for (var g = 0; g <= 4; g++) {
                var gy = Math.round(4 + (height - 8) * g / 4) + 0.5
                ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(width, gy); ctx.stroke()
            }
            ctx.fillStyle = "#64748b"
            ctx.font = "9px sans-serif"
            ctx.fillText(Math.round(top) + chart.unit, 4, 12)
            ctx.fillText("0", 4, height - 3)
            for (var s = 0; s < seriesList.length; s++) {
                var data = seriesList[s]
                var count = data.length
                if (count < 2) continue
                ctx.strokeStyle = colors[s] || "#22d3ee"
                ctx.lineWidth = dashed[s] ? 1 : 2
                ctx.setLineDash(dashed[s] ? [4, 3] : [])
                ctx.beginPath()
                var pen = false
                for (var i = 0; i < count; i++) {
                    var v = data[i]
                    if (v === null || v === undefined) { pen = false; continue }
                    var x = 4 + (width - 8) * i / (count - 1)
                    var y = 4 + (height - 8) * (1 - Math.min(v, top) / top)
                    if (!pen) { ctx.moveTo(x, y); pen = true } else ctx.lineTo(x, y)
                }
                ctx.stroke()
            }
        }
    }

    component StatTile: Card {
        id: tile
        property string label: ""
        property string value: "-"
        property string sub: ""
        Layout.preferredHeight: 74
        Layout.fillWidth: true
        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 10
            spacing: 1
            Text { text: tile.label; color: window.muted; font.pixelSize: window.fs(9); font.bold: true }
            Text { text: tile.value; color: window.textPrimary; font.family: "Cascadia Mono"; font.pixelSize: window.fs(18); font.bold: true }
            Text { text: tile.sub; color: "#556070"; font.family: "Cascadia Mono"; font.pixelSize: window.fs(9) }
        }
    }

    Component {
        id: robotsCatalogComponent
        ColumnLayout {
            width: contentLoader.width
            height: contentLoader.height
            spacing: 10
            Text { text: suiteBackend.uiText("DOCK_ROBOTS_CATALOG"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
            RowLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 12
                Item {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.preferredWidth: 1
                    Rectangle { anchors.fill: parent; color: "#0a0f14"; border.width: 1; border.color: "#1a2530" }
                    Image {
                        id: catalogImage
                        anchors.fill: parent
                        fillMode: Image.PreserveAspectFit
                        cache: false
                        asynchronous: true
                        visible: suiteBackend.catalogPreviewError === "" && suiteBackend.catalogPreviewVersion > 0
                        source: visible ? ("image://catalogFrame/" + suiteBackend.catalogPreviewVersion) : ""
                        MouseArea { hoverEnabled: true; ToolTip.visible: containsMouse; ToolTip.delay: 600; ToolTip.text: suiteBackend.uiText("TIP_UI_3DVIEW");
                            anchors.fill: parent
                            property real lastX: 0
                            property real lastY: 0
                            onPressed: function(mouse) { lastX = mouse.x; lastY = mouse.y }
                            onPositionChanged: function(mouse) {
                                suiteBackend.catalogPreviewOrbit(mouse.x - lastX, mouse.y - lastY)
                                lastX = mouse.x; lastY = mouse.y
                            }
                            onWheel: function(wheel) { suiteBackend.catalogPreviewZoom(wheel.angleDelta.y > 0 ? 0.9 : 1.1) }
                        }
                    }
                    Text {
                        anchors.fill: parent
                        anchors.margins: 20
                        visible: !catalogImage.visible
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                        wrapMode: Text.WordWrap
                        text: suiteBackend.catalogPreviewError
                        color: window.muted
                    }
                    Component.onCompleted: suiteBackend.refreshCatalogPreview()
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.preferredWidth: 1
                    spacing: 8
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RC_MAKER");
                            Layout.fillWidth: true
                            model: suiteBackend.catalogManufacturers
                            textRole: "label"
                            valueRole: "value"
                            onActivated: suiteBackend.setCatalogManufacturer(currentValue)
                        }
                        ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RC_DOF");
                            Layout.preferredWidth: 130
                            model: [suiteBackend.uiText("OPT_ALL_DOF"), "5-DOF", "6-DOF"]
                            onActivated: suiteBackend.setCatalogDof(currentIndex === 1 ? 5 : (currentIndex === 2 ? 6 : 0))
                        }
                    }
                    ListView {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        spacing: 3
                        model: suiteBackend.catalogRows
                        delegate: Rectangle {
                            required property var modelData
                            width: ListView.view.width
                            height: 34
                            radius: 8
                            color: modelData.selected ? "#1a4967" : window.panelAlt
                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 8
                                anchors.rightMargin: 8
                                CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RC_ENABLE");
                                    checked: modelData.enabled
                                    onToggled: suiteBackend.setCatalogModelEnabled(modelData.model, checked)
                                }
                                Text { text: modelData.model; color: window.textPrimary; font.pixelSize: window.fs(11); font.bold: modelData.selected; Layout.fillWidth: true; elide: Text.ElideRight }
                                Text { text: modelData.manufacturer; color: window.muted; font.pixelSize: window.fs(10) }
                            }
                            MouseArea { hoverEnabled: true; ToolTip.visible: containsMouse; ToolTip.delay: 600; ToolTip.text: suiteBackend.uiText("TIP_UI_RC_PICK");
                                anchors.fill: parent
                                anchors.leftMargin: 40
                                onClicked: suiteBackend.selectCatalogModel(modelData.model)
                            }
                            KeyTarget { objectName: "catalogRowKey"; anchors.leftMargin: 40; name: modelData.model; onActivated: suiteBackend.selectCatalogModel(modelData.model) }
                        }
                    }
                }
            }
        }
    }

    FileDialog {
        options: FileDialog.DontUseNativeDialog
        popupType: Popup.Item
        id: trainPlanDialog
        title: suiteBackend.uiText("PLANNING_TRAIN_LOAD")
        fileMode: FileDialog.OpenFile
        nameFilters: ["JSON (*.json)"]
        onAccepted: suiteBackend.openTrainPlan(selectedFile.toString())
    }

    Component {
        id: planningComponent
        ScrollView {
            width: contentLoader.width
            height: contentLoader.height
            clip: true
            contentWidth: availableWidth
            ColumnLayout {
                width: parent.width
                spacing: 10
                Text { text: suiteBackend.uiText("PLANNING_TITLE"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
                Text { text: suiteBackend.uiText("PLANNING_INTRO"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }

                Text { text: suiteBackend.uiText("PLANNING_SIM_TITLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(12) }
                Text { text: suiteBackend.uiText("PLANNING_SIM_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                TextArea { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PL_PLAN_TEXT");
                    id: planText
                    objectName: "planningPlanText"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 150
                    font.family: "monospace"
                    text: "{\n  \"steps\": [\n    {\"id\": \"a\", \"primitive\": \"MOVE_TO\", \"robot\": \"r1\", \"params\": {\"location\": \"bin\"}},\n    {\"id\": \"b\", \"primitive\": \"GRIP\", \"robot\": \"r1\", \"params\": {\"target\": \"pcb\"}, \"duration_s\": 0.5, \"depends_on\": [\"a\"]}\n  ],\n  \"constraints\": {\"workspace\": {\"min\": [0, 0, 0], \"max\": [500, 500, 300]}, \"locations\": {\"bin\": [200, 0, 100]}, \"robots\": [\"r1\"]}\n}"
                }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PL_SIM"); objectName: "planningSimulate"; text: suiteBackend.uiText("PLANNING_SIM_RUN"); enabled: suiteBackend.planningView.busy !== "sim" && suiteBackend.planningView.busy !== "traj"; onClicked: suiteBackend.simulatePlan(planText.text) }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PL_TRAJ"); objectName: "planningTrajectory"; text: suiteBackend.uiText("PLANNING_TRAJ_RUN"); enabled: suiteBackend.planningView.busy !== "sim" && suiteBackend.planningView.busy !== "traj"; onClicked: suiteBackend.checkPlanTrajectory(planText.text) }
                Text { text: suiteBackend.uiText("PLANNING_TRAJ_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "planningSimError"; visible: suiteBackend.planningView.simulationError !== ""; text: suiteBackend.planningView.simulationError; color: "#ee6b80"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                ColumnLayout {
                    visible: suiteBackend.planningView.simulation !== null && suiteBackend.planningView.simulation !== undefined
                    Layout.fillWidth: true
                    Text { objectName: "planningSimVerdict"; text: suiteBackend.planningView.simulation ? suiteBackend.planningView.simulation.verdictText : ""; color: suiteBackend.planningView.simulation && suiteBackend.planningView.simulation.accepted ? window.green : (suiteBackend.planningView.simulation && suiteBackend.planningView.simulation.unchecked ? window.amber : "#ee6b80"); font.bold: true; font.pixelSize: window.fs(12); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Text { objectName: "planningSimNotShownTitle"; visible: !!suiteBackend.planningView.simulation && suiteBackend.planningView.simulation.notShownTitle !== ""; text: suiteBackend.planningView.simulation ? suiteBackend.planningView.simulation.notShownTitle : ""; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                    Repeater {
                        model: suiteBackend.planningView.simulation ? suiteBackend.planningView.simulation.notShown : []
                        delegate: Text { required property var modelData; text: modelData; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    }
                    Text { text: suiteBackend.planningView.simulation ? suiteBackend.planningView.simulation.notExecuted : ""; color: "#556070"; font.pixelSize: window.fs(9) }
                    Repeater {
                        model: suiteBackend.planningView.simulation ? suiteBackend.planningView.simulation.violations : []
                        delegate: Text { required property var modelData; text: modelData; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    }
                    Repeater {
                        model: suiteBackend.planningView.simulation ? suiteBackend.planningView.simulation.timeline : []
                        delegate: Text { required property var modelData; text: modelData; color: window.textPrimary; font.family: "monospace"; font.pixelSize: window.fs(10) }
                    }
                    Text { text: suiteBackend.planningView.simulation ? suiteBackend.planningView.simulation.makespan : ""; color: "#556070"; font.pixelSize: window.fs(10) }
                }

                Text { text: suiteBackend.uiText("PLANNING_ETA_TITLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(12) }
                Text { text: suiteBackend.uiText("PLANNING_ETA_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PL_ETA"); objectName: "planningEtaLoad"; text: suiteBackend.uiText("PLANNING_ETA_LOAD"); enabled: suiteBackend.planningView.busy !== "eta"; onClicked: suiteBackend.loadPlanningEta() }
                Text { objectName: "planningEtaError"; visible: suiteBackend.planningView.etaError !== ""; text: suiteBackend.planningView.etaError; color: "#ee6b80"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                ColumnLayout {
                    visible: suiteBackend.planningView.eta !== null && suiteBackend.planningView.eta !== undefined
                    Layout.fillWidth: true
                    Text { text: suiteBackend.planningView.eta ? suiteBackend.planningView.eta.drain : ""; color: window.textPrimary; font.pixelSize: window.fs(11) }
                    Text { text: suiteBackend.planningView.eta ? suiteBackend.planningView.eta.empty : ""; color: "#556070"; font.pixelSize: window.fs(11) }
                    Repeater {
                        model: suiteBackend.planningView.eta ? suiteBackend.planningView.eta.rows : []
                        delegate: Text { required property var modelData; text: modelData; color: window.textPrimary; font.family: "monospace"; font.pixelSize: window.fs(10) }
                    }
                }

                Text { text: suiteBackend.uiText("PLANNING_RUL_TITLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(12) }
                Text { text: suiteBackend.uiText("PLANNING_RUL_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { text: suiteBackend.uiText("PLANNING_RUL_POINTS"); color: window.textPrimary; font.pixelSize: window.fs(10) }
                TextArea { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PL_RUL_POINTS"); id: rulPoints; objectName: "planningRulPoints"; Layout.fillWidth: true; Layout.preferredHeight: 90; font.family: "monospace" }
                Text { text: suiteBackend.uiText("PLANNING_RUL_LIMIT"); color: window.textPrimary; font.pixelSize: window.fs(10) }
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PL_RUL_LIMIT"); id: rulLimit; objectName: "planningRulLimit"; Layout.preferredWidth: 120 }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PL_RUL"); objectName: "planningRulRun"; text: suiteBackend.uiText("PLANNING_RUL_RUN"); enabled: suiteBackend.planningView.busy !== "rul"; onClicked: suiteBackend.estimateRul(rulPoints.text, rulLimit.text) }
                Text { objectName: "planningRulError"; visible: suiteBackend.planningView.rulError !== ""; text: suiteBackend.planningView.rulError; color: "#ee6b80"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "planningRulResult"; visible: suiteBackend.planningView.rul !== ""; text: suiteBackend.planningView.rul; color: window.textPrimary; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }

                Text { text: suiteBackend.uiText("PLANNING_TRAIN_TITLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(12) }
                Text { text: suiteBackend.uiText("PLANNING_TRAIN_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PL_TRAIN_LOAD"); objectName: "planningTrainLoad"; text: suiteBackend.uiText("PLANNING_TRAIN_LOAD"); onClicked: trainPlanDialog.open() }
                Text { objectName: "planningTrainError"; visible: suiteBackend.planningView.trainError !== ""; text: suiteBackend.planningView.trainError; color: "#ee6b80"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                ColumnLayout {
                    visible: suiteBackend.planningView.train !== null && suiteBackend.planningView.train !== undefined
                    Layout.fillWidth: true
                    Text { text: suiteBackend.planningView.train ? suiteBackend.planningView.train.name : ""; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(12) }
                    Text { text: suiteBackend.planningView.train ? suiteBackend.planningView.train.okText : ""; color: window.green; font.pixelSize: window.fs(11) }
                    Repeater {
                        model: suiteBackend.planningView.train ? suiteBackend.planningView.train.problems : []
                        delegate: Text { required property var modelData; text: modelData; color: "#ee6b80"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    }
                    Repeater {
                        model: suiteBackend.planningView.train ? suiteBackend.planningView.train.rows : []
                        delegate: Text { required property var modelData; text: modelData; color: window.textPrimary; font.family: "monospace"; font.pixelSize: window.fs(10) }
                    }
                }

                Text { text: suiteBackend.uiText("PLANNING_DL_TITLE"); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(12) }
                Text { text: suiteBackend.uiText("PLANNING_DL_HELP"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "planningWindows"; text: suiteBackend.planningView.windows; color: window.textPrimary; font.pixelSize: window.fs(11) }
                Text { text: suiteBackend.uiText("PLANNING_DL_DOWNSAMPLING"); color: "#556070"; font.pixelSize: window.fs(9) }
            }
        }
    }

    Component {
        id: ecosystemMapComponent
        ColumnLayout {
            id: mapRoot
            width: contentLoader.width
            height: contentLoader.height
            spacing: 8
            property var view: suiteBackend.mapView
            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                Text { text: suiteBackend.uiText("DOCK_ECOSYSTEM_MAP"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
                Item { Layout.fillWidth: true }
                CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_EM_EVIDENCE");
                    objectName: "ecoMapEvidenceToggle"
                    text: suiteBackend.uiText("ECOMAP_EVIDENCE_SHOW")
                    checked: mapRoot.view.showEvidence === true
                    onToggled: suiteBackend.setMapEvidence(checked)
                }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_GEN_REFRESH"); objectName: "ecoMapRefresh"; text: suiteBackend.uiText("ECOMAP_REFRESH"); onClicked: suiteBackend.refreshMap() }
            }
            Text { text: suiteBackend.uiText("ECOMAP_DESC"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
            Text { visible: mapRoot.view.showEvidence === true; text: suiteBackend.uiText("ECOMAP_EVIDENCE_HINT"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
            RowLayout {
                Layout.fillWidth: true
                spacing: 6
                Flow {
                    Layout.fillWidth: true
                    spacing: 6
                    Repeater {
                        model: mapRoot.view.filters
                        delegate: Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_EM_STATE");
                            required property var modelData
                            objectName: "ecoMapFilter_" + modelData.key
                            text: modelData.label
                            checkable: true
                            checked: modelData.selected
                            onClicked: suiteBackend.setMapFilter(modelData.key)
                        }
                    }
                }
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_EM_SEARCH");
                    objectName: "ecoMapSearch"
                    Layout.preferredWidth: 180
                    placeholderText: suiteBackend.uiText("ECOMAP_SEARCH")
                    text: mapRoot.view.search
                    color: window.textPrimary
                    onTextEdited: suiteBackend.setMapSearch(text)
                    background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                }
            }
            Text { objectName: "ecoMapEmpty"; visible: mapRoot.view.empty !== ""; text: mapRoot.view.empty; color: "#556070"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
            Text { visible: mapRoot.view.scanned !== ""; text: mapRoot.view.scanned; color: "#556070"; font.pixelSize: window.fs(9) }
            ListView {
                objectName: "ecoMapFamilies"
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                spacing: 10
                model: mapRoot.view.families
                delegate: ColumnLayout {
                    required property var modelData
                    width: ListView.view.width
                    spacing: 4
                    Text { text: modelData.family + " - " + modelData.count; color: "#7f8ea1"; font.bold: true; font.pixelSize: window.fs(10) }
                    Flow {
                        Layout.fillWidth: true
                        spacing: 6
                        Repeater {
                            model: modelData.tiles
                            delegate: Card {
                                required property var modelData
                                objectName: "ecoMapTile_" + modelData.name
                                width: 190
                                height: 78
                                border.color: modelData.colour
                                ColumnLayout {
                                    anchors.fill: parent
                                    anchors.margins: 8
                                    spacing: 1
                                    RowLayout {
                                        Layout.fillWidth: true
                                        spacing: 6
                                        Rectangle { width: 9; height: 9; radius: 5; color: modelData.colour }
                                        Text { text: modelData.short; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11); elide: Text.ElideRight; Layout.fillWidth: true }
                                    }
                                    Text { text: modelData.details; color: "#556070"; font.pixelSize: window.fs(9); elide: Text.ElideRight; Layout.fillWidth: true }
                                    RowLayout {
                                        Layout.fillWidth: true
                                        Text { text: modelData.stateLabel; color: modelData.colour; font.bold: true; font.pixelSize: window.fs(9) }
                                        Text { visible: modelData.drift; text: modelData.driftLabel; color: window.amber; font.bold: true; font.pixelSize: window.fs(9) }
                                    }
                                    Text { visible: modelData.evidence !== ""; text: modelData.evidence; color: modelData.evidenceColour; font.pixelSize: window.fs(9); elide: Text.ElideRight; Layout.fillWidth: true }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    Component {
        id: setupComponent
        Flickable {
            id: setupRoot
            width: contentLoader.width
            height: contentLoader.height
            contentWidth: width
            contentHeight: setupColumn.implicitHeight + 12
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            property var view: suiteBackend.setupView
            property var qr: (view && view.qr) ? view.qr : ({ "tooLong": true, "modules": [], "size": 0 })
            function stateColour(state) {
                if (state === "info") return window.cyan
                if (state === "done") return "#4fd08a"
                if (state === "todo" || state === "warn") return window.amber
                return "#556070"
            }
            ColumnLayout {
                id: setupColumn
                width: setupRoot.width - 14
                spacing: 8
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    Text { objectName: "setupTitle"; text: setupRoot.view.title || ""; color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    BusyIndicator { running: suiteBackend.setupBusy; visible: suiteBackend.setupBusy; implicitWidth: 22; implicitHeight: 22 }
                }
                Text { visible: (setupRoot.view.intro || "") !== ""; text: setupRoot.view.intro || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "setupError"; visible: (setupRoot.view.error || "") !== ""; text: setupRoot.view.error || ""; color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { objectName: "setupNotice"; visible: (setupRoot.view.notice || "") !== ""; text: setupRoot.view.notice || ""; color: setupRoot.view.noticeOk === true ? "#4fd08a" : window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Flow {
                    Layout.fillWidth: true
                    spacing: 6
                    Repeater {
                        model: setupRoot.view.parts || []
                        delegate: Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SETPART");
                            required property var modelData
                            objectName: "setupPart_" + modelData.id
                            text: modelData.label
                            checkable: true
                            checked: modelData.selected
                            onClicked: suiteBackend.setupPart(modelData.id)
                        }
                    }
                }
                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SETSEARCH");
                    objectName: "setupSearch"
                    visible: setupRoot.view.search !== undefined && setupRoot.view.search !== null
                    Layout.fillWidth: true
                    placeholderText: setupRoot.view.search ? setupRoot.view.search.placeholder : ""
                    text: setupRoot.view.search ? setupRoot.view.search.text : ""
                    selectByMouse: true
                    onTextEdited: suiteBackend.setupSearch(text)
                }
                Repeater {
                    model: setupRoot.view.groups || []
                    delegate: ColumnLayout {
                        required property var modelData
                        Layout.fillWidth: true
                        spacing: 4
                        Text { text: modelData.title; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(12); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Text { visible: (modelData.hint || "") !== ""; text: modelData.hint || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Flow {
                            Layout.fillWidth: true
                            spacing: 6
                            Repeater {
                                model: modelData.parts
                                delegate: Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SETPART");
                                    required property var modelData
                                    objectName: "setupChoice_" + modelData.id
                                    text: modelData.label
                                    checkable: true
                                    checked: modelData.selected
                                    onClicked: suiteBackend.setupPart(modelData.id)
                                }
                            }
                        }
                    }
                }
                Repeater {
                    model: setupRoot.view.facts || []
                    delegate: RowLayout {
                        required property var modelData
                        Layout.fillWidth: true
                        spacing: 8
                        Text { text: modelData.label + ":"; color: window.muted; font.pixelSize: window.fs(11) }
                        Text { objectName: "setupFact"; text: modelData.value; color: window.textPrimary; font.family: "Cascadia Mono"; font.pixelSize: window.fs(11); wrapMode: Text.WrapAnywhere; Layout.fillWidth: true }
                    }
                }
                Text { visible: (setupRoot.view.section || "") !== ""; text: setupRoot.view.section || ""; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(12); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { visible: (setupRoot.view.summary || "") !== ""; text: setupRoot.view.summary || ""; color: "#7f8ea1"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Canvas {
                    id: setupQrCanvas
                    objectName: "setupQrCanvas"
                    visible: setupRoot.qr.tooLong !== true
                    Layout.preferredWidth: 176
                    Layout.preferredHeight: 176
                    property var modules: setupRoot.qr.modules
                    onModulesChanged: requestPaint()
                    onPaint: {
                        var ctx = getContext("2d")
                        ctx.fillStyle = "#ffffff"
                        ctx.fillRect(0, 0, width, height)
                        var rows = modules
                        if (!rows || rows.length === 0) return
                        var side = setupRoot.qr.size
                        var cell = width / side
                        ctx.fillStyle = "#000000"
                        for (var r = 0; r < rows.length; r++)
                            for (var c = 0; c < rows[r].length; c++)
                                if (rows[r].charAt(c) === "1")
                                    ctx.fillRect((c + 4) * cell, (r + 4) * cell, Math.ceil(cell), Math.ceil(cell))
                    }
                }
                Repeater {
                    model: setupRoot.view.checks || []
                    delegate: RowLayout {
                        required property var modelData
                        objectName: "setupCheck_" + modelData.id
                        Layout.fillWidth: true
                        spacing: 8
                        Rectangle { width: 10; height: 10; radius: 5; color: setupRoot.stateColour(modelData.state); Layout.alignment: Qt.AlignTop; Layout.topMargin: 3 }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 1
                            Text { text: modelData.label; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            Text { visible: (modelData.hint || "") !== ""; text: modelData.hint || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        }
                    }
                }
                RowLayout {
                    visible: (setupRoot.view.headers || []).length > 0
                    Layout.fillWidth: true
                    spacing: 8
                    Repeater {
                        model: setupRoot.view.headers || []
                        delegate: Text { required property var modelData; text: modelData; color: "#7f8ea1"; font.bold: true; font.pixelSize: window.fs(10); Layout.fillWidth: true; Layout.preferredWidth: 1; elide: Text.ElideRight }
                    }
                }
                Repeater {
                    model: setupRoot.view.rows || []
                    delegate: RowLayout {
                        required property var modelData
                        objectName: "setupRow"
                        Layout.fillWidth: true
                        spacing: 8
                        Repeater {
                            model: modelData
                            delegate: Text { required property var modelData; text: modelData; color: window.textPrimary; font.pixelSize: window.fs(10); Layout.fillWidth: true; Layout.preferredWidth: 1; wrapMode: Text.WrapAnywhere }
                        }
                    }
                }
                Text { visible: (setupRoot.view.extraTitle || "") !== ""; text: setupRoot.view.extraTitle || ""; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(12); wrapMode: Text.WordWrap; Layout.fillWidth: true; Layout.topMargin: 6 }
                RowLayout {
                    visible: (setupRoot.view.extraHeaders || []).length > 0
                    Layout.fillWidth: true
                    spacing: 8
                    Repeater {
                        model: setupRoot.view.extraHeaders || []
                        delegate: Text { required property var modelData; text: modelData; color: "#7f8ea1"; font.bold: true; font.pixelSize: window.fs(10); Layout.fillWidth: true; Layout.preferredWidth: 1; elide: Text.ElideRight }
                    }
                }
                Repeater {
                    model: setupRoot.view.extraRows || []
                    delegate: RowLayout {
                        required property var modelData
                        objectName: "setupExtraRow"
                        Layout.fillWidth: true
                        spacing: 8
                        Repeater {
                            model: modelData
                            delegate: Text { required property var modelData; text: modelData; color: window.textPrimary; font.pixelSize: window.fs(10); Layout.fillWidth: true; Layout.preferredWidth: 1; wrapMode: Text.WordWrap }
                        }
                    }
                }
                Repeater {
                    model: setupRoot.view.toggles || []
                    delegate: CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SETCHECK");
                        required property var modelData
                        objectName: "setupToggle_" + modelData.id
                        text: modelData.label
                        checked: modelData.checked === true
                        enabled: modelData.enabled === true
                        palette.windowText: window.textPrimary
                        onToggled: suiteBackend.setupToggle(modelData.id, checked)
                    }
                }
                Flow {
                    Layout.fillWidth: true
                    spacing: 8
                    Repeater {
                        model: setupRoot.view.buttons || []
                        delegate: Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SETACTION");
                            required property var modelData
                            objectName: "setupButton_" + modelData.id
                            text: modelData.label
                            enabled: modelData.enabled === true && !suiteBackend.setupBusy
                            palette.buttonText: modelData.danger === true ? window.amber : window.textPrimary
                            onClicked: {
                                var id = modelData.id
                                if ((modelData.confirm || "") !== "")
                                    window.requestConfirm(modelData.label, modelData.confirm, function() { suiteBackend.setupButton(id) })
                                else
                                    suiteBackend.setupButton(id)
                            }
                        }
                    }
                }
                Text { objectName: "setupNote"; visible: (setupRoot.view.note || "") !== ""; text: setupRoot.view.note || ""; color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true; Layout.topMargin: 4 }
            }
        }
    }

    Component {
        id: ecosystemHealthComponent
        ColumnLayout {
            width: contentLoader.width
            height: contentLoader.height
            spacing: 8
            RowLayout {
                Layout.fillWidth: true
                Text { text: suiteBackend.uiText("DOCK_ECOSYSTEM_HEALTH"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
                Item { Layout.fillWidth: true }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_HM_TOUR_SCREEN"); objectName: "ecoHealthTour"; visible: suiteBackend.toursEnabled; text: suiteBackend.screenTourLabel; onClicked: suiteBackend.startTour("health") }
                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_GEN_REFRESH"); objectName: "ecoHealthRefresh"; text: suiteBackend.uiText("ECOHEALTH_REFRESH"); onClicked: suiteBackend.refreshEcoHealth() }
            }
            Text { text: suiteBackend.uiText("ECOHEALTH_DESC"); color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
            Text { objectName: "ecoHealthProblem"; visible: suiteBackend.ecoHealthStatus !== ""; text: suiteBackend.ecoHealthStatus; color: "#ee6b80"; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
            Text { visible: !suiteBackend.ecoHealthLoaded && suiteBackend.ecoHealthStatus === ""; text: suiteBackend.uiText("ECOHEALTH_LOADING"); color: "#556070"; font.pixelSize: window.fs(11) }
            Text { visible: suiteBackend.ecoHealthUnavailable; text: suiteBackend.uiText("ECOHEALTH_NOT_AVAILABLE"); color: window.amber; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
            Repeater {
                model: suiteBackend.ecoHealthNotices
                delegate: Text {
                    required property var modelData
                    objectName: "ecoHealthNotice"
                    text: modelData.text
                    color: modelData.level === "error" ? "#ee6b80" : (modelData.level === "warn" ? window.amber : window.muted)
                    font.pixelSize: window.fs(11)
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }
            }
            Flow {
                Layout.fillWidth: true
                spacing: 6
                Repeater {
                    model: suiteBackend.ecoHealthFilters
                    delegate: Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_EH_FILTER");
                        required property var modelData
                        objectName: "ecoHealthFilter_" + modelData.key
                        text: modelData.label
                        checkable: true
                        checked: modelData.selected
                        onClicked: suiteBackend.setEcoHealthFilter(modelData.key)
                    }
                }
            }
            Text { visible: suiteBackend.ecoHealthEmpty !== ""; text: suiteBackend.ecoHealthEmpty; color: "#556070"; font.pixelSize: window.fs(11) }
            ListView {
                objectName: "ecoHealthList"
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                model: suiteBackend.ecoHealthCards
                spacing: 6
                delegate: Card {
                    required property var modelData
                    width: ListView.view.width
                    height: 76
                    border.color: modelData.state === "down" ? "#ee6b80" : (modelData.state === "degraded" ? window.amber : window.panelBorder)
                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 2
                        RowLayout {
                            Layout.fillWidth: true
                            Text { text: modelData.name; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(12); elide: Text.ElideRight; Layout.fillWidth: true }
                            Text { text: modelData.stateLabel; color: modelData.state === "ok" ? window.green : (modelData.state === "down" ? "#ee6b80" : (modelData.state === "degraded" ? window.amber : window.muted)); font.bold: true; font.pixelSize: window.fs(10) }
                        }
                        Text { visible: modelData.reason !== ""; text: modelData.reason; color: window.muted; font.pixelSize: window.fs(10); elide: Text.ElideRight; Layout.fillWidth: true }
                        RowLayout {
                            Layout.fillWidth: true
                            Text { text: modelData.versions; color: "#556070"; font.pixelSize: window.fs(9); elide: Text.ElideRight; Layout.fillWidth: true }
                            Text { visible: modelData.drift; text: modelData.driftLabel; color: window.amber; font.bold: true; font.pixelSize: window.fs(9) }
                        }
                        Text { text: modelData.seen; color: "#556070"; font.pixelSize: window.fs(9); elide: Text.ElideRight; Layout.fillWidth: true }
                    }
                }
            }
            ColumnLayout {
                objectName: "nodeHealthPanel"
                visible: suiteBackend.nodeHealthRows.length > 0
                Layout.fillWidth: true
                spacing: 2
                Text { text: suiteBackend.nodeHealthTitle; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11) }
                Text { text: suiteBackend.nodeHealthHelp; color: "#556070"; font.pixelSize: window.fs(9); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Repeater {
                    model: suiteBackend.nodeHealthRows
                    delegate: ColumnLayout {
                        required property var modelData
                        objectName: "nodeHealthRow_" + modelData.slot
                        Layout.fillWidth: true
                        spacing: 0
                        RowLayout {
                            Layout.fillWidth: true
                            Text { text: modelData.title; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(10) }
                            Text { text: modelData.stateLabel; color: modelData.state === "heard" ? window.green : (modelData.state === "silent" ? window.amber : "#556070"); font.bold: true; font.pixelSize: window.fs(9) }
                        }
                        Text { visible: modelData.detail !== ""; text: modelData.detail; color: "#556070"; font.pixelSize: window.fs(9); elide: Text.ElideRight; Layout.fillWidth: true }
                        Text { visible: modelData.flags !== ""; text: modelData.flags; color: "#556070"; font.pixelSize: window.fs(9); elide: Text.ElideRight; Layout.fillWidth: true }
                    }
                }
            }
        }
    }

    Component {
        id: supervisorComponent
        ScrollView {
            id: supervisorScroll
            width: contentLoader.width
            height: contentLoader.height
            clip: true
            contentWidth: availableWidth
            ColumnLayout {
                id: supervisorBody
                width: supervisorScroll.availableWidth
                spacing: 10
                property var view: suiteBackend.supervisorView
                property var ver: suiteBackend.supervisorVersion
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 14
                    Text { text: suiteBackend.uiText("HEADING_SYSTEM_SUPERVISOR"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
                    Item { Layout.fillWidth: true }
                    Text { text: suiteBackend.supervisorLive; color: window.muted; font.pixelSize: window.fs(10) }
                    Text { text: supervisorBody.view.uptime ? supervisorBody.view.uptime : ""; color: window.muted; font.pixelSize: window.fs(10) }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SUPERVISOR_CSV"); objectName: "supervisorCsvButton"; text: suiteBackend.uiText("BTN_SAVE_CSV"); enabled: suiteBackend.supervisorCanExport; onClicked: supervisorCsvDialog.open() }
                    FileDialog {
                        options: FileDialog.DontUseNativeDialog
                        popupType: Popup.Item
                        id: supervisorCsvDialog
                        title: suiteBackend.uiText("BTN_SAVE_CSV")
                        fileMode: FileDialog.SaveFile
                        nameFilters: ["CSV (*.csv)"]
                        onAccepted: suiteBackend.exportSupervisorCsv(selectedFile.toString())
                    }
                    Repeater {
                        model: [
                            { name: suiteBackend.uiText("LBL_SUPERVISOR_WIFI"), state: supervisorBody.view.wifi },
                            { name: suiteBackend.uiText("LBL_SUPERVISOR_BLUETOOTH"), state: supervisorBody.view.bluetooth },
                            { name: suiteBackend.uiText("LBL_SUPERVISOR_ETHERNET"), state: supervisorBody.view.ethernet }
                        ]
                        delegate: Text {
                            required property var modelData
                            text: modelData.name
                            font.pixelSize: window.fs(9)
                            font.bold: true
                            color: modelData.state === "on" ? window.green : (modelData.state === "off" ? "#e05050" : "#3a4250")
                        }
                    }
                }
                Text { visible: suiteBackend.supervisorStatus !== ""; text: suiteBackend.supervisorStatus; color: window.amber; font.pixelSize: window.fs(11) }
                GridLayout {
                    Layout.fillWidth: true
                    columns: 6
                    columnSpacing: 8
                    Repeater {
                        model: supervisorBody.view.tiles ? supervisorBody.view.tiles : []
                        delegate: StatTile {
                            required property var modelData
                            label: modelData.label
                            value: modelData.value
                            sub: modelData.sub
                        }
                    }
                }
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    Card {
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        Layout.preferredHeight: 190
                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 10
                            Text { text: suiteBackend.uiText("LBL_SUPERVISOR_CPU_TREND"); color: window.muted; font.pixelSize: window.fs(9); font.bold: true }
                            LineChart {
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                maxValue: 100
                                unit: "%"
                                colors: ["#22d3ee"]
                                seriesList: supervisorBody.view.cpuSeries ? [supervisorBody.view.cpuSeries] : []
                            }
                        }
                    }
                    Card {
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        Layout.preferredHeight: 190
                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 10
                            spacing: 3
                            Text { text: suiteBackend.uiText("LBL_SUPERVISOR_CPU_CORES"); color: window.muted; font.pixelSize: window.fs(9); font.bold: true }
                            Flickable {
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                clip: true
                                contentHeight: coresColumn.implicitHeight
                                ColumnLayout {
                                    id: coresColumn
                                    width: parent.width
                                    spacing: 3
                                    Repeater {
                                        model: supervisorBody.view.cores ? supervisorBody.view.cores : []
                                        delegate: RowLayout {
                                            required property var modelData
                                            Layout.fillWidth: true
                                            Text { text: modelData.name; color: window.muted; font.pixelSize: window.fs(9); Layout.preferredWidth: 24 }
                                            ProgressBar { Layout.fillWidth: true; from: 0; to: 100; value: modelData.percent }
                                            Text { text: modelData.frequency; color: "#556070"; font.family: "Cascadia Mono"; font.pixelSize: window.fs(9); Layout.preferredWidth: 64; horizontalAlignment: Text.AlignRight }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    Card {
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        Layout.preferredHeight: 170
                        visible: supervisorBody.view.hasMemory === true
                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 10
                            Text { text: suiteBackend.uiText("LBL_SUPERVISOR_MEMORY_TREND"); color: window.muted; font.pixelSize: window.fs(9); font.bold: true }
                            LineChart {
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                maxValue: 100
                                unit: "%"
                                colors: ["#fbbf24", "#94a3b8"]
                                dashed: [false, true]
                                seriesList: supervisorBody.view.memUsedSeries ? [supervisorBody.view.memUsedSeries, supervisorBody.view.memCachedSeries] : []
                            }
                        }
                    }
                    Card {
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        Layout.preferredHeight: 170
                        visible: supervisorBody.view.hasTemps === true
                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 10
                            Text { text: suiteBackend.uiText("COMMON_TEMPERATURE"); color: window.muted; font.pixelSize: window.fs(9); font.bold: true }
                            LineChart {
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                unit: "°C"
                                colors: ["#fb7185", "#f472b6"]
                                seriesList: supervisorBody.view.cpuTempSeries ? [supervisorBody.view.cpuTempSeries, supervisorBody.view.rp1TempSeries] : []
                            }
                        }
                    }
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    visible: supervisorBody.view.hasTraffic === true
                    spacing: 8
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        StatTile {
                            visible: supervisorBody.view.wifiTotal !== undefined && supervisorBody.view.wifiTotal !== null
                            label: suiteBackend.uiText("LBL_SUPERVISOR_WIFI_TOTAL")
                            value: supervisorBody.view.wifiTotal ? supervisorBody.view.wifiTotal.total : "-"
                            sub: supervisorBody.view.wifiTotal ? supervisorBody.view.wifiTotal.sub : ""
                        }
                        StatTile {
                            visible: supervisorBody.view.ethernetTotal !== undefined && supervisorBody.view.ethernetTotal !== null
                            label: suiteBackend.uiText("LBL_SUPERVISOR_ETHERNET_TOTAL")
                            value: supervisorBody.view.ethernetTotal ? supervisorBody.view.ethernetTotal.total : "-"
                            sub: supervisorBody.view.ethernetTotal ? supervisorBody.view.ethernetTotal.sub : ""
                        }
                    }
                    Card {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 170
                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 10
                            Text { text: suiteBackend.uiText("LBL_SUPERVISOR_NETWORK_THROUGHPUT"); color: window.muted; font.pixelSize: window.fs(9); font.bold: true }
                            LineChart {
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                unit: " B/s"
                                colors: ["#38bdf8", "#38bdf8", "#fbbf24", "#fbbf24"]
                                dashed: [false, true, false, true]
                                seriesList: supervisorBody.view.rates ? [supervisorBody.view.rates.wifiRx, supervisorBody.view.rates.wifiTx, supervisorBody.view.rates.ethRx, supervisorBody.view.rates.ethTx] : []
                            }
                        }
                    }
                }
                Card {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 60 + 24 * (supervisorBody.view.processes ? supervisorBody.view.processes.length : 0)
                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 4
                        Text { text: suiteBackend.uiText("LBL_SUPERVISOR_PROCESSES"); color: window.muted; font.pixelSize: window.fs(9); font.bold: true }
                        RowLayout {
                            Layout.fillWidth: true
                            Text { text: suiteBackend.uiText("COL_SUPERVISOR_PID"); color: window.muted; font.pixelSize: window.fs(9); Layout.preferredWidth: 70 }
                            Text { text: suiteBackend.uiText("COL_SUPERVISOR_PROCESS"); color: window.muted; font.pixelSize: window.fs(9); Layout.fillWidth: true }
                            Text { text: suiteBackend.uiText("COL_SUPERVISOR_CPU_PERCENT"); color: window.muted; font.pixelSize: window.fs(9); Layout.preferredWidth: 70 }
                            Text { text: suiteBackend.uiText("COL_SUPERVISOR_MEM_PERCENT"); color: window.muted; font.pixelSize: window.fs(9); Layout.preferredWidth: 70 }
                            Text { text: suiteBackend.uiText("COL_SUPERVISOR_RSS"); color: window.muted; font.pixelSize: window.fs(9); Layout.preferredWidth: 80 }
                        }
                        Repeater {
                            model: supervisorBody.view.processes ? supervisorBody.view.processes : []
                            delegate: RowLayout {
                                required property var modelData
                                Layout.fillWidth: true
                                Text { text: modelData.pid; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); Layout.preferredWidth: 70 }
                                Text { text: modelData.name; color: window.textPrimary; font.pixelSize: window.fs(10); Layout.fillWidth: true; elide: Text.ElideRight }
                                Text { text: modelData.cpu; color: window.textPrimary; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); Layout.preferredWidth: 70 }
                                Text { text: modelData.mem; color: window.textPrimary; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); Layout.preferredWidth: 70 }
                                Text { text: modelData.rss; color: window.textPrimary; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); Layout.preferredWidth: 80 }
                            }
                        }
                    }
                }
            }
        }
    }

    Component {
        id: safetyLimitsComponent
        ScrollView {
            id: safetyScroll
            width: contentLoader.width
            height: contentLoader.height
            clip: true
            contentWidth: availableWidth
            ColumnLayout {
                id: safetyBody
                width: safetyScroll.availableWidth
                spacing: 12
                // The values being edited. They follow the server until the administrator touches something.
                property var form: suiteBackend.safetyForm
                property bool dirty: false
                property var hard: suiteBackend.safetyHard
                property string newModel: ""
                function edit(patch) {
                    var next = Object.assign({}, safetyBody.form, patch)
                    safetyBody.form = next
                    safetyBody.dirty = true
                }
                function editRow(index, patch) {
                    var rows = safetyBody.form.rows.slice()
                    rows[index] = Object.assign({}, rows[index], patch)
                    edit({ rows: rows })
                }
                // The motion request of version 2.0 (off as shipped): its own section of the form.
                readonly property var presetNames: ["slow", "medium", "fast"]
                readonly property var presetKeys: ["LBL_SAFETY_PRESET_SLOW", "LBL_SAFETY_PRESET_MEDIUM", "LBL_SAFETY_PRESET_FAST"]
                readonly property var typeNames: ["joint", "jog", "home", "stop_ramp"]
                readonly property var typeKeys: ["LBL_SAFETY_TYPE_JOINT", "LBL_SAFETY_TYPE_JOG", "LBL_SAFETY_TYPE_HOME", "LBL_SAFETY_TYPE_STOP_RAMP"]
                function editMotion(patch) {
                    edit({ motion: Object.assign({}, safetyBody.form.motion, patch) })
                }
                function editMotionTcp(name, value) {
                    var tcp = Object.assign({}, safetyBody.form.motion.tcp)
                    tcp[name] = value
                    editMotion({ tcp: tcp })
                }
                function toggleMotionType(name, on) {
                    var list = safetyBody.form.motion.allowedTypes.slice()
                    var at = list.indexOf(name)
                    if (on && at < 0) list.push(name)
                    if (!on && at >= 0) list.splice(at, 1)
                    editMotion({ allowedTypes: list })
                }
                Connections {
                    target: suiteBackend
                    function onSecurityChanged() {
                        if (suiteBackend.safetyMessage !== "") safetyBody.dirty = false
                        if (!safetyBody.dirty) safetyBody.form = suiteBackend.safetyForm
                        safetyBody.hard = suiteBackend.safetyHard
                    }
                }
                Text { text: suiteBackend.uiText("HEADING_SAFETY_LIMITS"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
                Text {
                    visible: !suiteBackend.safetyHasServer
                    text: suiteBackend.uiText("LBL_ES_NO_ACTIVE_SERVER")
                    color: window.muted
                }
                Text {
                    visible: suiteBackend.safetyHasServer && !suiteBackend.safetyIsAdmin
                    text: suiteBackend.uiText("MSG_SAFETY_ADMIN_ONLY")
                    color: window.amber
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }
                ColumnLayout {
                    visible: suiteBackend.safetyHasServer && suiteBackend.safetyIsAdmin
                    Layout.fillWidth: true
                    spacing: 12
                    Text { text: suiteBackend.uiText("MSG_SAFETY_INTRO"); color: window.muted; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Card {
                        Layout.fillWidth: true
                        Layout.preferredHeight: armColumn.implicitHeight + 28
                        ColumnLayout {
                            id: armColumn
                            anchors.fill: parent
                            anchors.margins: 14
                            spacing: 8
                            Text { text: suiteBackend.uiText("GROUP_SAFETY_ARMING"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                            CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_ARMREQ");
                                id: armRequiredBox
                                objectName: "armRequiredBox"
                                text: suiteBackend.uiText("LBL_SAFETY_ARM_REQUIRED")
                                checked: safetyBody.form.armRequired === true
                                onToggled: safetyBody.edit({ armRequired: checked })
                                palette.windowText: window.textPrimary
                            }
                            Text { text: suiteBackend.uiText("HINT_SAFETY_ARM_REQUIRED"); color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            RowLayout {
                                spacing: 8
                                Text { text: suiteBackend.uiText("LBL_SAFETY_ARM_TTL"); color: window.muted; Layout.preferredWidth: 260 }
                                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_ARMTTL");
                                    objectName: "armTtlField"
                                    text: safetyBody.form.armTtlSeconds !== undefined ? safetyBody.form.armTtlSeconds : ""
                                    onTextEdited: safetyBody.edit({ armTtlSeconds: text })
                                    Layout.preferredWidth: 90
                                    color: window.textPrimary
                                    background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                                }
                                Text { text: suiteBackend.uiText("LBL_SAFETY_BETWEEN") + " " + safetyBody.hard.armTtlMinS + " - " + safetyBody.hard.armTtlMaxS; color: "#556070"; font.pixelSize: window.fs(10) }
                            }
                            CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_REQCTRL");
                                id: requireControllerBox
                                objectName: "requireControllerBox"
                                text: suiteBackend.uiText("LBL_SAFETY_REQUIRE_CONTROLLER")
                                checked: safetyBody.form.requireControllerId === true
                                onToggled: safetyBody.edit({ requireControllerId: checked })
                                palette.windowText: window.textPrimary
                            }
                            Text { text: suiteBackend.uiText("HINT_SAFETY_REQUIRE_CONTROLLER"); color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            RowLayout {
                                spacing: 8
                                Text { text: suiteBackend.uiText("LBL_SAFETY_AUDIT_MOTION"); color: window.muted; Layout.preferredWidth: 260; wrapMode: Text.WordWrap }
                                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_AUDITSEC");
                                    objectName: "auditMotionField"
                                    text: safetyBody.form.auditMotionSeconds !== undefined ? safetyBody.form.auditMotionSeconds : ""
                                    onTextEdited: safetyBody.edit({ auditMotionSeconds: text })
                                    Layout.preferredWidth: 90
                                    color: window.textPrimary
                                    background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                                }
                                Text { text: suiteBackend.uiText("LBL_SAFETY_BETWEEN") + " " + safetyBody.hard.auditMotionMinS + " - " + safetyBody.hard.auditMotionMaxS; color: "#556070"; font.pixelSize: window.fs(10) }
                            }
                            Text { text: suiteBackend.uiText("HINT_SAFETY_AUDIT_MOTION"); color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        }
                    }
                    Card {
                        Layout.fillWidth: true
                        Layout.preferredHeight: limitsColumn.implicitHeight + 28
                        ColumnLayout {
                            id: limitsColumn
                            anchors.fill: parent
                            anchors.margins: 14
                            spacing: 6
                            Text { text: suiteBackend.uiText("GROUP_SAFETY_LIMITS"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                            Text {
                                text: suiteBackend.uiText("HINT_SAFETY_CEILINGS") + " " + safetyBody.hard.jogMaxAmount + " / " + safetyBody.hard.jogMaxAbsolute + " / " + safetyBody.hard.bedMaxC + " °C"
                                color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true
                            }
                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 6
                                Text { text: suiteBackend.uiText("COL_SAFETY_MODEL"); color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 150 }
                                Text { text: suiteBackend.uiText("COL_SAFETY_JOG_RELATIVE"); color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 130 }
                                Text { text: suiteBackend.uiText("COL_SAFETY_JOG_ABSOLUTE"); color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 130 }
                                Text { text: suiteBackend.uiText("COL_SAFETY_BED"); color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 130 }
                            }
                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 6
                                Text { text: suiteBackend.uiText("LBL_SAFETY_DEFAULT_ROW"); color: window.textPrimary; font.bold: true; Layout.preferredWidth: 150 }
                                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MAXSTEP");
                                    objectName: "defaultAmountField"
                                    text: safetyBody.form.defaultMaxAmount !== undefined ? safetyBody.form.defaultMaxAmount : ""
                                    onTextEdited: safetyBody.edit({ defaultMaxAmount: text })
                                    Layout.preferredWidth: 130; color: window.textPrimary
                                    background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                                }
                                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MAXABS");
                                    text: safetyBody.form.defaultMaxAbsolute !== undefined ? safetyBody.form.defaultMaxAbsolute : ""
                                    onTextEdited: safetyBody.edit({ defaultMaxAbsolute: text })
                                    Layout.preferredWidth: 130; color: window.textPrimary
                                    background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                                }
                                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_BEDMAX");
                                    text: safetyBody.form.defaultBedMaxC !== undefined ? safetyBody.form.defaultBedMaxC : ""
                                    onTextEdited: safetyBody.edit({ defaultBedMaxC: text })
                                    Layout.preferredWidth: 130; color: window.textPrimary
                                    background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                                }
                            }
                            Repeater {
                                // by index: a keystroke changes the data of a row, never the list of rows on screen
                                model: safetyBody.form.rows ? safetyBody.form.rows.length : 0
                                delegate: RowLayout {
                                    id: modelRow
                                    required property int index
                                    readonly property var modelData: safetyBody.form.rows[index] || ({ model: "", maxAmount: "", maxAbsolute: "", bedMaxC: "" })
                                    Layout.fillWidth: true
                                    spacing: 6
                                    Text { text: modelRow.modelData.model; color: window.textPrimary; font.family: "Cascadia Mono"; Layout.preferredWidth: 150; elide: Text.ElideRight }
                                    TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MSTEP");
                                        objectName: "safetyRowAmount" + modelRow.index
                                        text: modelRow.modelData.maxAmount
                                        placeholderText: suiteBackend.uiText("LBL_SAFETY_INHERIT")
                                        onTextEdited: safetyBody.editRow(modelRow.index, { maxAmount: text })
                                        Layout.preferredWidth: 130; color: window.textPrimary
                                        background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                                    }
                                    TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MABS");
                                        text: modelRow.modelData.maxAbsolute
                                        placeholderText: suiteBackend.uiText("LBL_SAFETY_INHERIT")
                                        onTextEdited: safetyBody.editRow(modelRow.index, { maxAbsolute: text })
                                        Layout.preferredWidth: 130; color: window.textPrimary
                                        background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                                    }
                                    TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MBED");
                                        text: modelRow.modelData.bedMaxC
                                        placeholderText: suiteBackend.uiText("LBL_SAFETY_INHERIT")
                                        onTextEdited: safetyBody.editRow(modelRow.index, { bedMaxC: text })
                                        Layout.preferredWidth: 130; color: window.textPrimary
                                        background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                                    }
                                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_RMMODEL");
                                        text: "×"
                                        implicitHeight: 26
                                        Accessible.name: suiteBackend.uiText("BTN_SAFETY_REMOVE_MODEL")
                                        onClicked: {
                                            var rows = safetyBody.form.rows.slice()
                                            rows.splice(modelRow.index, 1)
                                            safetyBody.edit({ rows: rows })
                                        }
                                    }
                                }
                            }
                            RowLayout {
                                spacing: 6
                                TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SF_NEWMODEL");
                                    id: newModelField
                                    objectName: "newModelField"
                                    placeholderText: suiteBackend.uiText("PLACEHOLDER_SAFETY_MODEL")
                                    Layout.preferredWidth: 260
                                    color: window.textPrimary
                                    background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                                }
                                Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_ADDMODEL");
                                    objectName: "safetyAddModelButton"
                                    text: suiteBackend.uiText("BTN_SAFETY_ADD_MODEL")
                                    onClicked: {
                                        var name = newModelField.text.trim()
                                        if (name === "") return
                                        var rows = safetyBody.form.rows.slice()
                                        rows.push({ model: name, maxAmount: "", maxAbsolute: "", bedMaxC: "" })
                                        safetyBody.edit({ rows: rows })
                                        newModelField.text = ""
                                    }
                                }
                            }
                        }
                    }
                    Card {
                        Layout.fillWidth: true
                        Layout.preferredHeight: motionColumn.implicitHeight + 28
                        ColumnLayout {
                            id: motionColumn
                            anchors.fill: parent
                            anchors.margins: 14
                            spacing: 8
                            Text { text: suiteBackend.uiText("GROUP_SAFETY_MOTION"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                            Text { text: suiteBackend.uiText("HINT_SAFETY_MOTION"); color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MOTION");
                                objectName: "motionEnabledBox"
                                text: suiteBackend.uiText("LBL_SAFETY_MOTION_ENABLED")
                                checked: safetyBody.form.motion !== undefined && safetyBody.form.motion.enabled === true
                                onToggled: safetyBody.editMotion({ enabled: checked })
                                palette.windowText: window.textPrimary
                            }
                            Text { text: suiteBackend.uiText("HINT_SAFETY_MOTION_ENABLED"); color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            RowLayout {
                                spacing: 8
                                Text { text: suiteBackend.uiText("LBL_SAFETY_MOTION_MAX_PRESET"); color: window.muted; Layout.preferredWidth: 260 }
                                ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PRESETDEF");
                                    objectName: "motionMaxPresetBox"
                                    model: [suiteBackend.uiText("LBL_SAFETY_PRESET_SLOW"), suiteBackend.uiText("LBL_SAFETY_PRESET_MEDIUM"), suiteBackend.uiText("LBL_SAFETY_PRESET_FAST")]
                                    currentIndex: safetyBody.form.motion === undefined ? 0 : safetyBody.presetNames.indexOf(safetyBody.form.motion.maxPreset)
                                    onActivated: function(index) { safetyBody.editMotion({ maxPreset: safetyBody.presetNames[index] }) }
                                    Layout.preferredWidth: 160
                                }
                            }
                            RowLayout {
                                spacing: 8
                                Text { text: suiteBackend.uiText("LBL_SAFETY_MOTION_DEFAULT_PRESET"); color: window.muted; Layout.preferredWidth: 260 }
                                ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_PRESETMAX");
                                    objectName: "motionDefaultPresetBox"
                                    model: [suiteBackend.uiText("LBL_SAFETY_PRESET_SLOW"), suiteBackend.uiText("LBL_SAFETY_PRESET_MEDIUM"), suiteBackend.uiText("LBL_SAFETY_PRESET_FAST")]
                                    currentIndex: safetyBody.form.motion === undefined ? 0 : safetyBody.presetNames.indexOf(safetyBody.form.motion.defaultPreset)
                                    onActivated: function(index) { safetyBody.editMotion({ defaultPreset: safetyBody.presetNames[index] }) }
                                    Layout.preferredWidth: 160
                                }
                            }
                            Text { text: suiteBackend.uiText("LBL_SAFETY_MOTION_TYPES"); color: window.muted }
                            Flow {
                                Layout.fillWidth: true
                                spacing: 12
                                Repeater {
                                    model: safetyBody.typeNames
                                    delegate: CheckBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_MOTIONTYPE");
                                        id: typeBox
                                        required property var modelData
                                        required property int index
                                        objectName: "motionType_" + typeBox.modelData
                                        text: suiteBackend.uiText(safetyBody.typeKeys[typeBox.index])
                                        checked: safetyBody.form.motion !== undefined && safetyBody.form.motion.allowedTypes.indexOf(typeBox.modelData) >= 0
                                        onToggled: safetyBody.toggleMotionType(typeBox.modelData, checked)
                                        palette.windowText: window.textPrimary
                                    }
                                }
                            }
                            Text { text: suiteBackend.uiText("HINT_SAFETY_MOTION_TYPES"); color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            Text { text: suiteBackend.uiText("LBL_SAFETY_MOTION_TCP"); color: window.muted }
                            Repeater {
                                model: safetyBody.presetNames
                                delegate: RowLayout {
                                    id: tcpRow
                                    required property var modelData
                                    required property int index
                                    spacing: 8
                                    Text { text: suiteBackend.uiText(safetyBody.presetKeys[tcpRow.index]); color: window.muted; Layout.preferredWidth: 120 }
                                    TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TCP");
                                        objectName: "motionTcp_" + tcpRow.modelData
                                        text: safetyBody.form.motion === undefined ? "" : safetyBody.form.motion.tcp[tcpRow.modelData]
                                        onTextEdited: safetyBody.editMotionTcp(tcpRow.modelData, text)
                                        Layout.preferredWidth: 130; color: window.textPrimary
                                        background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                                    }
                                }
                            }
                            Text { text: suiteBackend.uiText("HINT_SAFETY_MOTION_EVIDENCE"); color: "#556070"; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        }
                    }
                    RowLayout {
                        spacing: 10
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SAFESAVE");
                            objectName: "safetySaveButton"
                            text: suiteBackend.uiText("BTN_SAFETY_SAVE")
                            enabled: safetyBody.dirty
                            onClicked: {
                                var wantedForm = safetyBody.form
                                if (suiteBackend.safetyLimitsNeedsConfirmation(wantedForm))
                                    window.requestConfirm(suiteBackend.uiText("TITLE_SAFETY_LOWER"), suiteBackend.uiText("MSG_SAFETY_LOWER_CONFIRM"), function() { suiteBackend.saveSafetyLimits(wantedForm) })
                                else
                                    suiteBackend.saveSafetyLimits(wantedForm)
                            }
                        }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_SAFEDEF");
                            text: suiteBackend.uiText("BTN_SAFETY_DEFAULTS")
                            onClicked: { safetyBody.form = suiteBackend.safetyDefaultsForm(); safetyBody.dirty = true }
                        }
                        Text { visible: suiteBackend.safetyMessage !== ""; text: suiteBackend.safetyMessage; color: window.green; font.bold: true; font.pixelSize: window.fs(11) }
                        Text { visible: suiteBackend.safetyError !== ""; text: suiteBackend.safetyError; color: "#ee6b80"; font.bold: true; font.pixelSize: window.fs(11) }
                    }
                }
            }
        }
    }

    Component {
        id: auditRecordComponent
        ColumnLayout {
            width: contentLoader.width
            height: contentLoader.height
            spacing: 8
            Text { text: suiteBackend.uiText("HEADING_AUDIT_RECORD"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
            Text {
                visible: !suiteBackend.auditHasServer
                text: suiteBackend.uiText("LBL_ES_NO_ACTIVE_SERVER")
                color: window.muted
            }
            Text {
                visible: suiteBackend.auditHasServer && !suiteBackend.auditIsAdmin
                text: suiteBackend.uiText("AUDIT_ADMIN_ONLY")
                color: window.amber
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
            }
            ColumnLayout {
                visible: suiteBackend.auditHasServer && suiteBackend.auditIsAdmin
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 8
                Text { text: suiteBackend.uiText("AUDIT_INTRO"); color: window.muted; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8
                    ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_AU_TYPE");
                        id: auditTypeCombo
                        objectName: "auditTypeCombo"
                        Layout.preferredWidth: 220
                        model: suiteBackend.auditTypeOptions
                        textRole: "label"
                        valueRole: "value"
                        Component.onCompleted: currentIndex = indexOfValue(suiteBackend.auditType)
                        onActivated: suiteBackend.setAuditType(currentValue)
                    }
                    ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_AU_ROBOT");
                        id: auditRobotCombo
                        objectName: "auditRobotCombo"
                        Layout.preferredWidth: 220
                        model: suiteBackend.auditRobotOptions
                        textRole: "label"
                        valueRole: "value"
                        Component.onCompleted: currentIndex = Math.max(0, indexOfValue(suiteBackend.auditRobot))
                        onActivated: suiteBackend.setAuditRobot(currentValue)
                    }
                    ComboBox {
                        id: auditLimitCombo
                        Layout.preferredWidth: 100
                        model: suiteBackend.auditLimits
                        Component.onCompleted: currentIndex = model.indexOf(suiteBackend.auditLimit)
                        onActivated: suiteBackend.setAuditLimit(model[currentIndex])
                        ToolTip.visible: hovered
                        ToolTip.text: suiteBackend.uiText("AUDIT_FILTER_LIMIT")
                    }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_AU_REFRESH"); objectName: "auditRefreshButton"; text: suiteBackend.uiText("AUDIT_REFRESH"); enabled: !suiteBackend.auditBusy; onClicked: suiteBackend.refreshAudit() }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_AU_VERIFY"); objectName: "auditVerifyButton"; text: suiteBackend.uiText("AUDIT_VERIFY"); enabled: !suiteBackend.auditBusy; onClicked: suiteBackend.verifyAudit() }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_AU_EXPORT"); objectName: "auditExportButton"; text: suiteBackend.uiText("AUDIT_EXPORT"); enabled: !suiteBackend.auditBusy; onClicked: auditExportDialog.open() }
                }
                Text { visible: suiteBackend.auditMessage !== ""; text: suiteBackend.auditMessage; color: window.green; font.bold: true; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { visible: suiteBackend.auditError !== ""; text: suiteBackend.auditError; color: "#ee6b80"; font.bold: true; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Repeater {
                    model: suiteBackend.auditChain
                    delegate: Text {
                        required property var modelData
                        Layout.fillWidth: true
                        text: modelData.text
                        color: modelData.ok ? window.green : "#ee6b80"
                        font.bold: true
                        font.pixelSize: window.fs(11)
                        wrapMode: Text.WordWrap
                    }
                }
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8
                    Text { text: suiteBackend.uiText("AUDIT_COL_SEQ"); color: "#556070"; font.bold: true; font.pixelSize: window.fs(10); Layout.preferredWidth: 40 }
                    Text { text: suiteBackend.uiText("COMMON_TIME"); color: "#556070"; font.bold: true; font.pixelSize: window.fs(10); Layout.preferredWidth: 130 }
                    Text { text: suiteBackend.uiText("COMMON_TYPE"); color: "#556070"; font.bold: true; font.pixelSize: window.fs(10); Layout.preferredWidth: 130 }
                    Text { text: suiteBackend.uiText("AUDIT_COL_OUTCOME"); color: "#556070"; font.bold: true; font.pixelSize: window.fs(10); Layout.preferredWidth: 70 }
                    Text { text: suiteBackend.uiText("COMMON_ACCOUNT"); color: "#556070"; font.bold: true; font.pixelSize: window.fs(10); Layout.preferredWidth: 90 }
                    Text { text: suiteBackend.uiText("AUDIT_COL_CONTROLLER"); color: "#556070"; font.bold: true; font.pixelSize: window.fs(10); Layout.preferredWidth: 110 }
                    Text { text: suiteBackend.uiText("AUDIT_COL_ADDRESS"); color: "#556070"; font.bold: true; font.pixelSize: window.fs(10); Layout.preferredWidth: 100 }
                    Text { text: suiteBackend.uiText("COMMON_ROBOT"); color: "#556070"; font.bold: true; font.pixelSize: window.fs(10); Layout.preferredWidth: 90 }
                    Text { text: suiteBackend.uiText("AUDIT_COL_DETAIL"); color: "#556070"; font.bold: true; font.pixelSize: window.fs(10); Layout.fillWidth: true }
                }
                ListView {
                    objectName: "auditList"
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    model: suiteBackend.auditRows
                    delegate: RowLayout {
                        required property var modelData
                        width: ListView.view.width
                        spacing: 8
                        Text { textFormat: Text.PlainText; text: modelData.seq; color: "#556070"; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); Layout.preferredWidth: 40 }
                        Text { textFormat: Text.PlainText; text: modelData.time; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); Layout.preferredWidth: 130 }
                        Text { textFormat: Text.PlainText; text: modelData.type; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(10); Layout.preferredWidth: 130; elide: Text.ElideRight }
                        Text { textFormat: Text.PlainText; text: modelData.outcome; color: modelData.outcomeKind === "ok" ? window.green : (modelData.outcomeKind === "refused" ? window.amber : "#ee6b80"); font.bold: true; font.pixelSize: window.fs(10); Layout.preferredWidth: 70 }
                        Text { textFormat: Text.PlainText; text: modelData.account; color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 90; elide: Text.ElideRight }
                        Text { textFormat: Text.PlainText; text: modelData.controller; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); Layout.preferredWidth: 110; elide: Text.ElideRight }
                        Text { textFormat: Text.PlainText; text: modelData.address; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); Layout.preferredWidth: 100; elide: Text.ElideRight }
                        Text { textFormat: Text.PlainText; text: modelData.robot; color: window.muted; font.pixelSize: window.fs(10); Layout.preferredWidth: 90; elide: Text.ElideRight }
                        Text { textFormat: Text.PlainText; text: modelData.detail; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); Layout.fillWidth: true; elide: Text.ElideRight }
                    }
                }
            }
        }
    }

    Component {
        id: usersComponent
        ColumnLayout {
            width: contentLoader.width
            height: contentLoader.height
            spacing: 8
            Dialog {
                id: usersDeleteDialog
                property string target: ""
                anchors.centerIn: Overlay.overlay
                modal: true
                width: 380
                title: suiteBackend.uiText("USERS_DELETE_TITLE")
                standardButtons: Dialog.Yes | Dialog.No
                background: Rectangle { color: window.panel; radius: 16; border.width: 1; border.color: window.panelBorder }
                contentItem: Text { text: suiteBackend.uiText("USERS_DELETE_CONFIRM").replace("{username}", usersDeleteDialog.target); color: window.textPrimary; wrapMode: Text.WordWrap }
                onAccepted: suiteBackend.deleteUser(usersDeleteDialog.target)
            }
            Dialog {
                id: totpResetDialog
                property string target: ""
                anchors.centerIn: Overlay.overlay
                modal: true
                width: 380
                title: suiteBackend.uiText("TOTP_RESET_BUTTON")
                standardButtons: Dialog.Yes | Dialog.No
                background: Rectangle { color: window.panel; radius: 16; border.width: 1; border.color: window.panelBorder }
                contentItem: Text { text: suiteBackend.uiText("TOTP_RESET_CONFIRM").replace("{username}", totpResetDialog.target); color: window.textPrimary; wrapMode: Text.WordWrap }
                onAccepted: suiteBackend.resetUserTotp(totpResetDialog.target)
            }
            Text { text: suiteBackend.uiText("HEADING_USERS"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
            Text {
                visible: !suiteBackend.usersHasServer
                text: suiteBackend.uiText("LBL_ES_NO_ACTIVE_SERVER")
                color: window.muted
            }
            Text {
                visible: suiteBackend.usersHasServer && !suiteBackend.usersIsAdmin
                text: suiteBackend.uiText("USERS_ADMIN_ONLY")
                color: window.amber
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
            }
            ColumnLayout {
                visible: suiteBackend.usersHasServer && suiteBackend.usersIsAdmin
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 8
                Text { text: suiteBackend.uiText("USERS_INTRO"); color: window.muted; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { visible: suiteBackend.usersMessage !== ""; text: suiteBackend.usersMessage; color: window.green; font.bold: true; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { visible: suiteBackend.usersError !== ""; text: suiteBackend.usersError; color: "#ee6b80"; font.bold: true; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8
                    Text { text: suiteBackend.uiText("USERS_COL_USERNAME"); color: "#556070"; font.bold: true; font.pixelSize: window.fs(10); Layout.preferredWidth: 180 }
                    Text { text: suiteBackend.uiText("USERS_COL_ROLE"); color: "#556070"; font.bold: true; font.pixelSize: window.fs(10); Layout.preferredWidth: 110 }
                    Text { text: suiteBackend.uiText("USERS_COL_CREATED"); color: "#556070"; font.bold: true; font.pixelSize: window.fs(10); Layout.fillWidth: true }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_GEN_REFRESH"); objectName: "usersRefreshButton"; text: suiteBackend.uiText("USERS_REFRESH"); enabled: !suiteBackend.usersBusy; onClicked: suiteBackend.refreshUsers() }
                }
                ListView {
                    objectName: "usersList"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 170
                    clip: true
                    model: suiteBackend.usersRows
                    delegate: RowLayout {
                        required property var modelData
                        width: ListView.view.width
                        spacing: 8
                        Text { textFormat: Text.PlainText; text: modelData.username + (modelData.own ? " (" + suiteBackend.uiText("USERS_YOU") + ")" : ""); color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11); Layout.preferredWidth: 180; elide: Text.ElideRight }
                        Text { text: modelData.roleLabel; color: modelData.role === "admin" ? window.green : window.cyan; font.bold: true; font.pixelSize: window.fs(10); Layout.preferredWidth: 110 }
                        Text { text: modelData.created; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); Layout.fillWidth: true; elide: Text.ElideRight }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_TOTPRESET");
                            objectName: "usersTotpResetButton"
                            text: suiteBackend.uiText("TOTP_RESET_BUTTON")
                            enabled: !suiteBackend.usersBusy
                            onClicked: { totpResetDialog.target = modelData.username; totpResetDialog.open() }
                        }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_US_DELETE");
                            objectName: "usersDeleteButton"
                            text: suiteBackend.uiText("COMMON_DELETE")
                            enabled: !suiteBackend.usersBusy
                            onClicked: { usersDeleteDialog.target = modelData.username; usersDeleteDialog.open() }
                        }
                    }
                }
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 16
                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.alignment: Qt.AlignTop
                        spacing: 6
                        Text { text: suiteBackend.uiText("USERS_CHANGE_TITLE"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                        ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_US_RENAME_PICK");
                            id: usersChangeAccount
                            objectName: "usersChangeAccount"
                            Layout.fillWidth: true
                            model: suiteBackend.usersRows
                            textRole: "username"
                            displayText: currentIndex < 0 ? suiteBackend.uiText("USERS_SELECT_ACCOUNT") : currentText
                            currentIndex: -1
                            property string chosen: ""
                            onActivated: chosen = currentText
                            onModelChanged: {
                                var at = -1
                                var rows = suiteBackend.usersRows
                                for (var i = 0; i < rows.length; i++)
                                    if (rows[i].username === chosen)
                                        at = i
                                currentIndex = at
                            }
                        }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_US_NEWNAME");
                            id: usersChangeName
                            objectName: "usersChangeName"
                            Layout.fillWidth: true
                            placeholderText: suiteBackend.uiText("USERS_NEW_USERNAME")
                            color: window.textPrimary
                            background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                        }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_NEWPASS");
                            id: usersChangePassword
                            objectName: "usersChangePassword"
                            Layout.fillWidth: true
                            echoMode: pwEye6.revealed ? TextInput.Normal : TextInput.Password
                            rightPadding: 44
                            EyeButton { id: pwEye6 }
                            placeholderText: suiteBackend.uiText("COMMON_PASSWORD")
                            color: window.textPrimary
                            background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                        }
                        ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_US_ROLE");
                            id: usersChangeRole
                            objectName: "usersChangeRole"
                            Layout.fillWidth: true
                            model: [{ "value": "", "label": suiteBackend.uiText("USERS_ROLE_UNCHANGED") }].concat(suiteBackend.usersRoleOptions)
                            textRole: "label"
                            valueRole: "value"
                        }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_US_RENAME");
                            objectName: "usersChangeButton"
                            text: suiteBackend.uiText("USERS_APPLY")
                            enabled: !suiteBackend.usersBusy
                            onClicked: {
                                suiteBackend.updateUser(usersChangeAccount.currentIndex < 0 ? "" : usersChangeAccount.currentText, usersChangeName.text, usersChangePassword.text, usersChangeRole.currentValue)
                                usersChangePassword.text = ""
                            }
                        }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.alignment: Qt.AlignTop
                        spacing: 6
                        Text { text: suiteBackend.uiText("USERS_CREATE_TITLE"); color: window.cyan; font.bold: true; font.pixelSize: window.fs(12) }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_US_NAME");
                            id: usersNewName
                            objectName: "usersNewName"
                            Layout.fillWidth: true
                            placeholderText: suiteBackend.uiText("USERS_COL_USERNAME")
                            color: window.textPrimary
                            background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                        }
                        TextField { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_ACCPASS");
                            id: usersNewPassword
                            objectName: "usersNewPassword"
                            Layout.fillWidth: true
                            echoMode: pwEye7.revealed ? TextInput.Normal : TextInput.Password
                            rightPadding: 44
                            EyeButton { id: pwEye7 }
                            placeholderText: suiteBackend.uiText("COMMON_PASSWORD")
                            color: window.textPrimary
                            background: Rectangle { radius: 8; color: window.panelAlt; border.width: 1; border.color: window.panelBorder }
                        }
                        ComboBox { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_US_ROLE");
                            id: usersNewRole
                            objectName: "usersNewRole"
                            Layout.fillWidth: true
                            model: suiteBackend.usersRoleOptions
                            textRole: "label"
                            valueRole: "value"
                        }
                        Text { text: suiteBackend.uiText("USERS_ROLE_HINT"); color: window.muted; font.pixelSize: window.fs(10); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_US_CREATE");
                            objectName: "usersCreateButton"
                            text: suiteBackend.uiText("USERS_CREATE_BUTTON")
                            enabled: !suiteBackend.usersBusy
                            onClicked: {
                                suiteBackend.createUser(usersNewName.text, usersNewPassword.text, usersNewRole.currentValue)
                                usersNewPassword.text = ""
                            }
                        }
                    }
                }
                Item { Layout.fillHeight: true }
            }
        }
    }

    Component {
        id: submittedModelsComponent
        ColumnLayout {
            width: contentLoader.width
            height: contentLoader.height
            spacing: 8
            FileDialog {
                options: FileDialog.DontUseNativeDialog
                popupType: Popup.Item
                id: modelUrdfSaveDialog
                property string category: ""
                property string slug: ""
                title: suiteBackend.uiText("MODELS_SAVE")
                fileMode: FileDialog.SaveFile
                nameFilters: ["URDF (*.urdf)"]
                onAccepted: suiteBackend.saveModelUrdf(modelUrdfSaveDialog.category, modelUrdfSaveDialog.slug, selectedFile.toString())
            }
            Text { text: suiteBackend.uiText("HEADING_SUBMITTED_MODELS"); color: window.cyan; font.family: "Bahnschrift"; font.bold: true; font.pixelSize: window.fs(16) }
            Text {
                visible: !suiteBackend.modelsHasServer
                text: suiteBackend.uiText("LBL_ES_NO_ACTIVE_SERVER")
                color: window.muted
            }
            ColumnLayout {
                visible: suiteBackend.modelsHasServer
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 8
                Text { text: suiteBackend.uiText("MODELS_INTRO"); color: window.muted; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { visible: suiteBackend.modelsMessage !== ""; text: suiteBackend.modelsMessage; color: window.green; font.bold: true; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { visible: suiteBackend.modelsError !== ""; text: suiteBackend.modelsError; color: "#ee6b80"; font.bold: true; font.pixelSize: window.fs(11); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Text { visible: suiteBackend.modelsError === "" && !suiteBackend.modelsBusy && suiteBackend.modelsRows.length === 0; text: suiteBackend.uiText("MODELS_NONE"); color: window.muted; font.pixelSize: window.fs(11) }
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8
                    Text { text: suiteBackend.uiText("COMMON_NAME"); color: "#556070"; font.bold: true; font.pixelSize: window.fs(10); Layout.preferredWidth: 200 }
                    Text { text: suiteBackend.uiText("MODELS_COL_CATEGORY"); color: "#556070"; font.bold: true; font.pixelSize: window.fs(10); Layout.preferredWidth: 140 }
                    Text { text: suiteBackend.uiText("MODELS_COL_DATE"); color: "#556070"; font.bold: true; font.pixelSize: window.fs(10); Layout.preferredWidth: 150 }
                    Text { text: suiteBackend.uiText("MODELS_COL_ATTRIBUTION"); color: "#556070"; font.bold: true; font.pixelSize: window.fs(10); Layout.fillWidth: true }
                    Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_GEN_REFRESH"); objectName: "modelsRefreshButton"; text: suiteBackend.uiText("MODELS_REFRESH"); enabled: !suiteBackend.modelsBusy; onClicked: suiteBackend.refreshModels() }
                }
                ListView {
                    objectName: "modelsList"
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    model: suiteBackend.modelsRows
                    delegate: RowLayout {
                        required property var modelData
                        width: ListView.view.width
                        spacing: 8
                        Text { text: modelData.name; color: window.textPrimary; font.bold: true; font.pixelSize: window.fs(11); Layout.preferredWidth: 200; elide: Text.ElideRight }
                        Text { text: modelData.category; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); Layout.preferredWidth: 140; elide: Text.ElideRight }
                        Text { text: modelData.submitted; color: window.muted; font.family: "Cascadia Mono"; font.pixelSize: window.fs(10); Layout.preferredWidth: 150; elide: Text.ElideRight }
                        Text { objectName: "modelsAttribution"; text: modelData.attribution; color: window.muted; font.pixelSize: window.fs(10); Layout.fillWidth: true; elide: Text.ElideRight }
                        Button { ToolTip.visible: hovered; ToolTip.text: suiteBackend.uiText("TIP_UI_URDFSAVE");
                            objectName: "modelsSaveButton"
                            text: suiteBackend.uiText("MODELS_SAVE")
                            onClicked: { modelUrdfSaveDialog.category = modelData.category; modelUrdfSaveDialog.slug = modelData.slug; modelUrdfSaveDialog.open() }
                        }
                    }
                }
            }
        }
    }
}
