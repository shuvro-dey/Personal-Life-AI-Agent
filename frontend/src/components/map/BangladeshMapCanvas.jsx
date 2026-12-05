import React, { useEffect, useRef, useState } from "react";
import { Map as MapLibreMap } from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { Compass, Maximize2, Minimize2 } from "lucide-react";

const BANGLADESH_BOUNDS = [
  [87.9, 20.6],
  [92.8, 26.7],
];

function computeFeatureBounds(featureOrCollection) {
  let minLon = Infinity;
  let minLat = Infinity;
  let maxLon = -Infinity;
  let maxLat = -Infinity;

  const visitCoords = (coords) => {
    if (!Array.isArray(coords)) return;
    if (typeof coords[0] === "number" && typeof coords[1] === "number") {
      minLon = Math.min(minLon, coords[0]);
      maxLon = Math.max(maxLon, coords[0]);
      minLat = Math.min(minLat, coords[1]);
      maxLat = Math.max(maxLat, coords[1]);
    } else {
      coords.forEach(visitCoords);
    }
  };

  const features =
    featureOrCollection?.type === "FeatureCollection"
      ? featureOrCollection.features || []
      : featureOrCollection
      ? [featureOrCollection]
      : [];

  features.forEach((f) => visitCoords(f.geometry?.coordinates));

  if (!Number.isFinite(minLon)) return BANGLADESH_BOUNDS;
  return [
    [minLon, minLat],
    [maxLon, maxLat],
  ];
}

export function BangladeshMapCanvas({
  geojson,
  viewMode = "3d",
  activeDivision = "all",
  selectedDistrictId = null,
  onSelectDistrict,
  zoomSignal = 0,
  zoomDelta = 0,
  resetSignal = 0,
  language = "en",
}) {
  const containerRef = useRef(null);
  const wrapperRef = useRef(null);
  const mapRef = useRef(null);
  const [mapReady, setMapReady] = useState(false);
  const [hoveredDistrict, setHoveredDistrict] = useState(null);
  const [hoverPos, setHoverPos] = useState({ x: 0, y: 0 });
  const [isFullscreen, setIsFullscreen] = useState(false);

  const onSelectRef = useRef(onSelectDistrict);
  onSelectRef.current = onSelectDistrict;

  // Initialize MapLibre instance once
  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = new MapLibreMap({
      container: containerRef.current,
      style: {
        version: 8,
        sources: {},
        layers: [
          {
            id: "sky-ocean-bg",
            type: "background",
            paint: {
              "background-color": "#dceeff",
            },
          },
        ],
      },
      bounds: BANGLADESH_BOUNDS,
      fitBoundsOptions: { padding: 28 },
      pitch: viewMode === "3d" ? 44 : 0,
      bearing: viewMode === "3d" ? -10 : 0,
      maxZoom: 12,
      minZoom: 5.2,
      attributionControl: false,
    });

    map.on("load", () => {
      map.addSource("bd-districts", {
        type: "geojson",
        data: geojson || { type: "FeatureCollection", features: [] },
      });

      // Flat 2D Fill Layer
      map.addLayer({
        id: "districts-fill",
        type: "fill",
        source: "bd-districts",
        layout: {
          visibility: viewMode === "flat" ? "visible" : "none",
        },
        paint: {
          "fill-color": ["get", "division_color"],
          "fill-opacity": 0.88,
        },
      });

      // 3D Extruded Polygons Layer
      map.addLayer({
        id: "districts-extrusion",
        type: "fill-extrusion",
        source: "bd-districts",
        layout: {
          visibility: viewMode === "3d" ? "visible" : "none",
        },
        paint: {
          "fill-extrusion-color": ["get", "division_color"],
          "fill-extrusion-height": 18000,
          "fill-extrusion-base": 0,
          "fill-extrusion-opacity": 0.92,
        },
      });

      // Crisp White District Boundaries
      map.addLayer({
        id: "districts-outline",
        type: "line",
        source: "bd-districts",
        paint: {
          "line-color": "#ffffff",
          "line-width": 1.25,
          "line-opacity": 0.9,
        },
      });

      // Hover Highlight Layer
      map.addLayer({
        id: "districts-hover-outline",
        type: "line",
        source: "bd-districts",
        filter: ["==", ["get", "id"], ""],
        paint: {
          "line-color": "#0f172a",
          "line-width": 2.2,
        },
      });

      // Selected District Glow Border
      map.addLayer({
        id: "districts-selected-outline",
        type: "line",
        source: "bd-districts",
        filter: ["==", ["get", "id"], ""],
        paint: {
          "line-color": "#1d4ed8",
          "line-width": 3,
        },
      });

      const interactiveLayers = ["districts-fill", "districts-extrusion"];

      interactiveLayers.forEach((layerId) => {
        map.on("mousemove", layerId, (e) => {
          map.getCanvas().style.cursor = "pointer";
          const feature = e.features?.[0];
          if (feature?.properties) {
            const props = feature.properties;
            setHoveredDistrict(props);
            setHoverPos({ x: e.point.x, y: e.point.y });
            map.setFilter("districts-hover-outline", ["==", ["get", "id"], props.id]);
          }
        });

        map.on("mouseleave", layerId, () => {
          map.getCanvas().style.cursor = "";
          setHoveredDistrict(null);
          map.setFilter("districts-hover-outline", ["==", ["get", "id"], ""]);
        });

        map.on("click", layerId, (e) => {
          const feature = e.features?.[0];
          if (feature?.properties?.id && onSelectRef.current) {
            onSelectRef.current(feature.properties.id);
          }
        });
      });

      setMapReady(true);
    });

    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
      setMapReady(false);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Update GeoJSON data whenever loaded or changed
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady || !geojson) return;
    const source = map.getSource("bd-districts");
    if (source) {
      source.setData(geojson);
    }
  }, [geojson, mapReady]);

  // Update 2D / 3D mode smoothly
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;

    if (viewMode === "3d") {
      map.setLayoutProperty("districts-fill", "visibility", "none");
      map.setLayoutProperty("districts-extrusion", "visibility", "visible");
      map.easeTo({ pitch: 44, bearing: -10, duration: 550 });
    } else {
      map.setLayoutProperty("districts-extrusion", "visibility", "none");
      map.setLayoutProperty("districts-fill", "visibility", "visible");
      map.easeTo({ pitch: 0, bearing: 0, duration: 550 });
    }
  }, [viewMode, mapReady]);

  // Apply Division filter & Selected highlight
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;

    const divFilter =
      activeDivision && activeDivision !== "all"
        ? ["==", ["get", "division_en"], activeDivision]
        : null;

    map.setPaintProperty("districts-fill", "fill-opacity", [
      "case",
      ["==", ["get", "id"], selectedDistrictId || ""],
      1,
      divFilter ? ["case", divFilter, 0.92, 0.22] : 0.88,
    ]);

    map.setPaintProperty("districts-extrusion", "fill-extrusion-opacity", [
      "case",
      ["==", ["get", "id"], selectedDistrictId || ""],
      1,
      divFilter ? ["case", divFilter, 0.95, 0.22] : 0.9,
    ]);

    map.setPaintProperty("districts-extrusion", "fill-extrusion-height", [
      "case",
      ["==", ["get", "id"], selectedDistrictId || ""],
      42000,
      divFilter ? ["case", divFilter, 22000, 6000] : 18000,
    ]);

    map.setFilter("districts-selected-outline", [
      "==",
      ["get", "id"],
      selectedDistrictId || "",
    ]);
  }, [activeDivision, selectedDistrictId, mapReady]);

  // Fly to selected district
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady || !geojson || !selectedDistrictId) return;

    const feature = geojson.features?.find(
      (f) => f.properties?.id === selectedDistrictId
    );
    if (feature) {
      const bounds = computeFeatureBounds(feature);
      map.fitBounds(bounds, {
        padding: 70,
        maxZoom: 9.2,
        duration: 700,
        pitch: viewMode === "3d" ? 46 : 0,
        bearing: viewMode === "3d" ? -10 : 0,
      });
    }
  }, [selectedDistrictId, geojson, mapReady, viewMode]);

  // Zoom to selected division when changed (if no specific district selected)
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady || !geojson) return;
    if (selectedDistrictId) return;

    if (activeDivision === "all") {
      map.fitBounds(BANGLADESH_BOUNDS, {
        padding: 28,
        duration: 600,
        pitch: viewMode === "3d" ? 44 : 0,
        bearing: viewMode === "3d" ? -10 : 0,
      });
    } else {
      const divFeatures = (geojson.features || []).filter(
        (f) => f.properties?.division_en === activeDivision
      );
      if (divFeatures.length > 0) {
        const bounds = computeFeatureBounds({
          type: "FeatureCollection",
          features: divFeatures,
        });
        map.fitBounds(bounds, {
          padding: 45,
          duration: 650,
          pitch: viewMode === "3d" ? 44 : 0,
          bearing: viewMode === "3d" ? -10 : 0,
        });
      }
    }
  }, [activeDivision, geojson, mapReady, selectedDistrictId, viewMode]);

  // Handle Zoom In / Zoom Out signals
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady || zoomSignal === 0) return;
    if (zoomDelta > 0) {
      map.zoomIn({ duration: 280 });
    } else if (zoomDelta < 0) {
      map.zoomOut({ duration: 280 });
    }
  }, [zoomSignal, zoomDelta, mapReady]);

  // Handle Reset View signal
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady || resetSignal === 0) return;
    map.fitBounds(BANGLADESH_BOUNDS, {
      padding: 28,
      duration: 600,
      pitch: viewMode === "3d" ? 44 : 0,
      bearing: viewMode === "3d" ? -10 : 0,
    });
  }, [resetSignal, mapReady, viewMode]);

  const toggleFullscreen = async () => {
    if (!wrapperRef.current) return;
    try {
      if (!document.fullscreenElement) {
        await wrapperRef.current.requestFullscreen();
        setIsFullscreen(true);
      } else {
        await document.exitFullscreen();
        setIsFullscreen(false);
      }
    } catch {
      // Ignore fullscreen denial
    }
  };

  useEffect(() => {
    const onFsChange = () => {
      setIsFullscreen(Boolean(document.fullscreenElement));
      setTimeout(() => mapRef.current?.resize(), 120);
    };
    document.addEventListener("fullscreenchange", onFsChange);
    return () => document.removeEventListener("fullscreenchange", onFsChange);
  }, []);

  return (
    <div
      ref={wrapperRef}
      className="relative w-full h-[380px] sm:h-[440px] lg:h-[490px] rounded-[20px] overflow-hidden border border-sky-200/90 dark:border-sky-900/50 shadow-[0_14px_34px_-12px_rgba(37,99,235,0.22)] bg-gradient-to-b from-sky-200 via-sky-100 to-blue-200"
    >
      {/* MapLibre GL Canvas */}
      <div ref={containerRef} className="w-full h-full" />

      {/* Compass Rose Badge (Top Right) */}
      <div className="absolute top-3.5 right-3.5 z-10 w-10 h-10 rounded-full bg-slate-900/80 text-white backdrop-blur-md border border-white/25 flex flex-col items-center justify-center shadow-md pointer-events-none select-none">
        <span className="text-[9px] font-bold leading-none tracking-wider text-sky-300">N</span>
        <Compass className="w-4 h-4 text-white mt-0.5" />
      </div>

      {/* Hover Tooltip */}
      {hoveredDistrict && (
        <div
          className="pointer-events-none absolute z-20 px-3 py-1.5 rounded-xl bg-white/95 dark:bg-slate-900/95 border border-sky-200 dark:border-slate-700 shadow-lg text-xs backdrop-blur-md -translate-x-1/2 -translate-y-full"
          style={{
            left: Math.max(80, hoverPos.x),
            top: Math.max(48, hoverPos.y - 12),
          }}
        >
          <p className="font-semibold text-slate-900 dark:text-white whitespace-nowrap">
            {hoveredDistrict.name_en} • {hoveredDistrict.name_bn}
          </p>
          <p className="text-[10px] text-sky-700 dark:text-sky-300 flex items-center gap-1.5">
            <span
              className="w-2 h-2 rounded-full inline-block"
              style={{ backgroundColor: hoveredDistrict.division_color }}
            />
            <span>
              {language === "bn"
                ? `${hoveredDistrict.division_bn} বিভাগ`
                : `${hoveredDistrict.division_en} Division`}
            </span>
          </p>
        </div>
      )}

      {/* Bottom-Left Country Pill */}
      <div className="absolute bottom-3.5 left-3.5 z-10 inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-white/90 dark:bg-slate-900/90 border border-sky-200/80 dark:border-slate-700 shadow-sm backdrop-blur-md text-xs font-semibold text-slate-800 dark:text-slate-100">
        <span className="w-4 h-4 rounded-full bg-emerald-700 flex items-center justify-center shrink-0">
          <span className="w-2 h-2 rounded-full bg-rose-500" />
        </span>
        <span>{language === "bn" ? "বাংলাদেশ" : "Bangladesh"}</span>
      </div>

      {/* Bottom-Right Fullscreen Button */}
      <button
        type="button"
        onClick={toggleFullscreen}
        title={isFullscreen ? "Exit fullscreen" : "Fullscreen map"}
        aria-label="Toggle map fullscreen"
        className="absolute bottom-3.5 right-3.5 z-10 w-9 h-9 rounded-xl bg-white/90 dark:bg-slate-900/90 border border-sky-200/80 dark:border-slate-700 text-slate-700 dark:text-slate-200 hover:bg-white shadow-sm flex items-center justify-center transition-colors"
      >
        {isFullscreen ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
      </button>
    </div>
  );
}
