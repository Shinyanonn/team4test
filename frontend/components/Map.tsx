'use client';

import { MapContainer, TileLayer, Marker, Popup, useMap } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';
import { useState, useEffect } from 'react';

// Leafletのデフォルトアイコンが正しく表示されない問題の修正
const defaultIcon = L.icon({
  iconUrl: '/marker-icon.png',
  iconRetinaUrl: '/marker-icon-2x.png',
  shadowUrl: '/marker-shadow.png',
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  shadowSize: [41, 41],
});

L.Marker.prototype.options.icon = defaultIcon;

function MapInfo() {
  const map = useMap();
  const [info, setInfo] = useState({
    center: map.getCenter(),
    zoom: map.getZoom(),
  });

  useEffect(() => {
    const onMove = () => {
      setInfo({
        center: map.getCenter(),
        zoom: map.getZoom(),
      });
    };

    map.on('move', onMove);
    map.on('zoom', onMove);

    return () => {
      map.off('move', onMove);
      map.off('zoom', onMove);
    };
  }, [map]);

  return (
    <div
      style={{
        position: 'absolute',
        top: 10,
        right: 10,
        backgroundColor: 'rgba(255, 255, 255, 0.7)',
        padding: '10px',
        borderRadius: '5px',
        zIndex: 1000,
        fontFamily: 'monospace',
      }}
    >
      <div>緯度: {info.center.lat.toFixed(6)}</div>
      <div>経度: {info.center.lng.toFixed(6)}</div>
      <div>ズーム: {info.zoom}</div>
    </div>
  );
}

const Map = () => {
  const position: [number, number] = [35.681236, 139.767125]; // 東京駅の座標

  return (
    <MapContainer
      center={position}
      zoom={15}
      style={{ height: '100vh', width: '100%' }}
    >
      <MapInfo />
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <Marker position={position}>
        <Popup>東京駅</Popup>
      </Marker>
    </MapContainer>
  );
};

export default Map;