import { BackCanvas } from '../canvases/back-canvas';
import { FrontCanvas } from '../canvases/front-canvas';
export class OsdSelectionHandler {
    viewer;
    /**
     * used for drawing shapes
     */
    frontCanvas;
    /**
     * used to display fixed shapes
     */
    backCanvas;
    resizeObserver;
    constructor(viewer) {
        this.viewer = viewer;
        this.frontCanvas = new FrontCanvas(viewer);
        this.backCanvas = new BackCanvas();
        this.viewer.addHandler('animation', this.requestUpdate.bind(this));
        this.viewer.addHandler('animation-start', this.requestUpdate.bind(this));
        this.viewer.addHandler('animation-finish', this.requestUpdate.bind(this));
        this.viewer.addHandler('zoom', this.updateZoom.bind(this));
        this.viewer.addOnceHandler('open', this.init.bind(this));
        this.viewer.addOnceHandler('resize', this.onResize.bind(this));
        this.viewer.addOnceHandler('close', this.dispose.bind(this));
        this.resizeObserver = new ResizeObserver(this.setCanvasSize.bind(this));
        if (this.viewer.isOpen()) {
            this.init();
        }
    }
    onResize() {
        this.requestUpdate();
    }
    dispose() {
        this.resizeObserver.unobserve(this.viewer.drawer.container);
    }
    setCanvasSize() {
        const { width, height } = this.viewer.drawer.container.getBoundingClientRect();
        this.frontCanvas.resize(width, height);
        this.backCanvas.resize(width, height);
    }
    init() {
        this.frontCanvas.mount(this.viewer.container);
        this.backCanvas.mount(this.viewer.container);
        this.setCanvasSize();
        this.updateLoop();
        this.resizeObserver.observe(this.viewer.drawer.container);
    }
    updateZoom(zoomData) {
        this.frontCanvas.zoom = zoomData.zoom ?? 1;
        this.backCanvas.zoom = zoomData.zoom ?? 1;
    }
    requestUpdate() {
        this.frontCanvas.requestUpdate();
        this.backCanvas.requestUpdate();
    }
    updateLoop() {
        this.frontCanvas.update();
        this.backCanvas.update();
        requestAnimationFrame(this.updateLoop.bind(this));
    }
    addShape(shape) {
        this.backCanvas.add(shape);
    }
    removeShape(shape) {
        this.backCanvas.remove(shape);
    }
    clear() {
        this.backCanvas.clear();
    }
}
//# sourceMappingURL=handler.js.map