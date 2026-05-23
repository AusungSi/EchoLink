export class CanvasBase {
    static BASE_Z_INDEX = 1;
    needsUpdate = false;
    zoomVal = 1;
    canvas;
    context2d;
    container;
    shapes = new Map();
    get zoom() {
        return this.zoomVal;
    }
    set zoom(val) {
        this.zoomVal = val;
        this.requestUpdate();
    }
    get isActive() {
        return this.canvas.style.pointerEvents === 'all';
    }
    constructor() {
        this.canvas = document.createElement('canvas');
        this.context2d = this.canvas.getContext('2d');
        this.setCanvasStyle();
    }
    setCanvasStyle() {
        this.canvas.style.width = '100%';
        this.canvas.style.height = '100%';
        this.canvas.style.position = 'absolute';
        this.canvas.style.pointerEvents = 'none';
        this.deactivate();
        this.show();
    }
    requestUpdate() {
        this.needsUpdate = true;
    }
    update() {
        if (this.needsUpdate) {
            this.render();
            this.needsUpdate = false;
        }
    }
    render() {
        this.clearCtx();
        [...this.shapes.values()]
            .filter((s) => !s.isDisposed && !s.hidden)
            .map((shape) => shape.draw(this.context2d));
    }
    clearCtx() {
        this.context2d.clearRect(0, 0, this.canvas.width, this.canvas.height);
    }
    clear() {
        this.shapes.clear();
        this.requestUpdate();
    }
    add(shape) {
        if (!shape || this.shapes.has(shape.id)) {
            return;
        }
        this.shapes.set(shape.id, shape);
        this.requestUpdate();
    }
    remove(shape) {
        if (shape && this.shapes.has(shape.id)) {
            this.shapes.delete(shape.id);
            this.requestUpdate();
        }
    }
    mount(container) {
        container.appendChild(this.canvas);
        this.container = container;
        this.requestUpdate();
    }
    resize(width, height) {
        this.canvas.width = width;
        this.canvas.height = height;
        this.requestUpdate();
    }
    activate() {
        this.canvas.style.pointerEvents = 'all';
        this.canvas.style.zIndex = `${CanvasBase.BASE_Z_INDEX + 1}`;
        this.requestUpdate();
    }
    deactivate() {
        this.canvas.style.pointerEvents = 'none';
        this.canvas.style.zIndex = `${CanvasBase.BASE_Z_INDEX}`;
        this.requestUpdate();
    }
    show() {
        this.canvas.style.visibility = 'visible';
        this.requestUpdate();
    }
    hide() {
        this.canvas.style.visibility = 'hidden';
    }
}
//# sourceMappingURL=canvas-base.js.map