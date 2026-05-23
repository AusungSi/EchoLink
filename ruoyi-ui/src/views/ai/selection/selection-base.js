export class SelectionBase {
    onSelection;
    selection;
    isEnabled = false;
    constructor(onSelection) {
        this.onSelection = onSelection;
    }
    enable() {
        this.isEnabled = true;
    }
    disable() {
        this.isEnabled = false;
    }
    toggleState() {
        this.isEnabled ? this.disable() : this.enable();
    }
}
//# sourceMappingURL=selection-base.js.map