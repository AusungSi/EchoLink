// OpenSeadragon canvas Overlay plugin 0.0.1 based on svg overlay plugin

(function() {

  if (!window.OpenSeadragon) {
    window.OpenSeadragon = require('openseadragon');
    // console.error('[openseadragon-canvas-overlay] requires OpenSeadragon');
    // return;
  }

  fabric.Object.prototype.noScaleCache = false;
  // ----------
  OpenSeadragon.Viewer.prototype.fabricjsOverlay = function() {


    this._fabricjsOverlayInfo = new Overlay(this);
    return this._fabricjsOverlayInfo;
  };
  // static counter for multiple overlays differentiation
  var counter = (function () {
    var i = 1;

    return function () {
      return i++;
    }
  })();
  // ----------
  var Overlay = function(viewer) {
    var self = this;

    this._viewer = viewer;

    this._containerWidth = 0;
    this._containerHeight = 0;
    this.figureChange = false;
    this._canvasdiv = document.createElement( 'div');
    this._canvasdiv.style.position = 'absolute';
    this._canvasdiv.style.left = 0;
    this._canvasdiv.style.top = 0;
    this._canvasdiv.style.width = '100%';
    this._canvasdiv.style.height = '100%';
    this._viewer.canvas.appendChild(this._canvasdiv);

    this._canvas = document.createElement('canvas');

    this._id='osd-overlaycanvas-'+counter();
    this._canvas.setAttribute('id', this._id);
    this._canvasdiv.appendChild(this._canvas);
    this.resize();
    this._fabricCanvas=new fabric.Canvas(this._canvas);
    // disable fabric selection because default click is tracked by OSD
    this._fabricCanvas.selection=false;
    // this._fabricCanvas.perPixelTargetFind = true;
    // this._fabricCanvas.targetFindHit = true;
    // this._fabricCanvas.altSelectionKey = 'ctrlKey'
    this._fabricCanvas.preserveObjectStacking = true
    // this._fabricCanvas.targetFindTolerance = 50;
    // prevent OSD click elements on fabric objects
    this._fabricCanvas.on('mouse:down', function (options) {
      if (options.target) {
        options.e.preventDefault();
        options.e.stopPropagation();
      }
    });


    this._viewer.addHandler('update-viewport', function() {
      self.resize();
      self.resizecanvas();
      // self.onZoomChange();   //此处需要注释，好像不会有副作用

    });

    this._viewer.addHandler('open', function() {
      self.resize();
      self.resizecanvas();
      self.onZoomChange();
    });

    this.resize();
  };

  // ----------
  Overlay.prototype = {
    originStrokeWidth: 1,
    // ----------
    canvas: function() {
      return this._canvas;
    },
    fabricCanvas: function() {
      return this._fabricCanvas;
    },
    // ----------
    clear: function() {
      this._fabricCanvas.clearAll();
    },
    // ----------
    resize: function() {

      if (this._containerWidth !== this._viewer.container.clientWidth) {
        this._containerWidth = this._viewer.container.clientWidth;
        this._canvasdiv.setAttribute('width', this._containerWidth);
        this._canvas.setAttribute('width', this._containerWidth);
        this.figureChange = true;
      }

      if (this._containerHeight !== this._viewer.container.clientHeight) {
        this._containerHeight = this._viewer.container.clientHeight;
        this._canvasdiv.setAttribute('height', this._containerHeight);
        this._canvas.setAttribute('height', this._containerHeight);
        this.figureChange = true;
      }


    },
    resizecanvas: function() {
      var origin = new OpenSeadragon.Point(0, 0);
      var viewportZoom = this._viewer.viewport.getZoom(true);
      var image1 = this._viewer.world.getItemAt(0);
      var zoom = image1.viewportToImageZoom(viewportZoom);

      this._fabricCanvas.setZoom(zoom);

      if (this.figureChange) {
        this.figureChange = false;
        this._fabricCanvas.setDimensions({
          width: this._containerWidth,
          height: this._containerHeight,
        });
      }
      var image1WindowPoint = image1.imageToWindowCoordinates(origin);
      var x=Math.round(image1WindowPoint.x);
      var y=Math.round(image1WindowPoint.y);
      var canvasOffset=this._canvasdiv.getBoundingClientRect();

      var pageScroll = OpenSeadragon.getPageScroll();
      this._fabricCanvas.absolutePan(new fabric.Point(canvasOffset.left - x + pageScroll.x, canvasOffset.top - y + pageScroll.y));

    },
    onZoomChange: function () {
      for (let object of this._fabricCanvas.getObjects()) {
      let strokeWidth = object.originStrokeWidth / this._fabricCanvas.getZoom();
        object.set('strokeWidth', strokeWidth);
        // can also update other things here
      }
    }

  };

})();
