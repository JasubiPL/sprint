// Generado desde web/js/physics.js y web/js/track.js
const CARS=[
 {
  "id": "mustang",
  "name": "MUST DH 2026",
  "kind": "V8 5.2 supercargado",
  "note": "Empuja desde abajo y se deja cruzar. Pesa más en las curvas.",
  "hp": 806,
  "kmh": 290,
  "t100": 3.2,
  "mass": 1859,
  "color": "#0b3f9c",
  "ev": false
 },
 {
  "id": "f458",
  "name": "Ferri 458 Italia",
  "kind": "V8 4.5 atmosférico",
  "note": "Gira a 9,000 rpm. Ligero, preciso y muy noble.",
  "hp": 570,
  "kmh": 325,
  "t100": 3.4,
  "mass": 1485,
  "color": "#a80b10",
  "ev": false
 },
 {
  "id": "f488",
  "name": "Ferri 488 GTB",
  "kind": "V8 3.9 biturbo",
  "note": "Equilibrado: salida fuerte y mucho agarre.",
  "hp": 670,
  "kmh": 330,
  "t100": 3,
  "mass": 1475,
  "color": "#a80b10",
  "ev": false
 },
 {
  "id": "c720",
  "name": "Claren 720S",
  "kind": "V8 4.0 biturbo",
  "note": "Alerón activo que frena contigo. Rapidísimo en recta.",
  "hp": 720,
  "kmh": 341,
  "t100": 2.9,
  "mass": 1419,
  "color": "#d6d9de",
  "ev": false
 },
 {
  "id": "c750",
  "name": "Claren 750S",
  "kind": "V8 4.0 biturbo",
  "note": "El más ligero y el ganador de la intro. Exige manos.",
  "hp": 750,
  "kmh": 332,
  "t100": 2.8,
  "mass": 1389,
  "color": "#f2620f",
  "ev": false
 },
 {
  "id": "u9",
  "name": "VYD Yangwang U9",
  "kind": "Eléctrico, cuatro motores",
  "note": "El que mejor arranca. Frena antes: pesa casi 2.5 toneladas.",
  "hp": 1306,
  "kmh": 309,
  "t100": 2.36,
  "mass": 2475,
  "color": "#7d8db4",
  "ev": true
 },
 {
  "id": "seal",
  "name": "VYD Seal",
  "kind": "Eléctrico, dos motores",
  "note": "Sedán de calle entre superdeportivos. Arranca fuerte y llega a 180 km/h.",
  "hp": 530,
  "kmh": 180,
  "t100": 3.8,
  "mass": 2185,
  "color": "#9db9cb",
  "ev": true
 },
 {
  "id": "sf90",
  "name": "Ferri SF90 XX",
  "kind": "Híbrido, V8 4.0 biturbo",
  "note": "Híbrido de pista con placas. Se pega al piso en las curvas.",
  "hp": 1030,
  "kmh": 320,
  "t100": 2.3,
  "mass": 1560,
  "color": "#85898f",
  "ev": true
 },
 {
  "id": "zl1",
  "name": "Maro ZL1 1LE",
  "kind": "V8 6.2 supercargado",
  "note": "Muscle de pista: alerón fijo, mucho agarre y frenadas tardías.",
  "hp": 659,
  "kmh": 306,
  "t100": 3.6,
  "mass": 1732,
  "color": "#e6e7e8",
  "ev": false
 },
 {
  "id": "demon",
  "name": "Chaleger Demon 170",
  "kind": "V8 6.2 supercargado, E85",
  "note": "Nadie sale más rápido. En las curvas cuesta detenerlo.",
  "hp": 1039,
  "kmh": 243,
  "t100": 2.1,
  "mass": 1941,
  "color": "#767c85",
  "ev": false
 }
];
const TRACKS=[{"id":"circuito","name":"Circuito","km":"989 m","turns":8,"climb":"Plana","note":"Gradas llenas y muros cerca.","map":"M82.4 54.3L80.0 54.3L77.7 54.3L75.3 54.3L73.0 54.3L70.6 54.3L68.3 54.3L65.9 54.3L63.5 54.3L61.2 54.3L58.8 54.3L56.5 54.3L54.1 54.3L51.8 54.3L49.4 54.3L47.1 54.3L44.7 54.3L42.4 54.3L40.0 54.3L37.7 54.3L35.3 54.3L33.0 54.3L30.6 54.3L28.3 54.3L25.9 54.3L23.6 54.3L21.2 54.3L18.9 54.3L16.5 54.3L14.2 54.1L12.0 53.4L10.0 52.1L8.4 50.4L7.2 48.4L6.6 46.1L6.0 43.8L5.4 41.5L4.9 39.3L4.3 37.0L4.0 34.7L4.3 32.3L5.2 30.2L6.6 28.3L8.5 26.9L10.4 25.6L12.4 24.3L14.4 23.0L16.3 21.7L18.3 20.5L20.6 19.8L22.9 19.7L25.2 20.2L27.3 21.2L29.1 22.7L30.6 24.5L32.1 26.3L33.6 28.1L35.1 30.0L36.8 31.6L38.8 32.8L41.1 33.4L43.4 33.5L45.8 33.5L48.1 33.5L50.5 33.5L52.8 33.5L55.2 33.5L57.5 33.5L59.9 33.5L62.2 33.3L64.4 32.4L66.3 31.0L67.9 29.3L69.4 27.5L71.0 25.8L72.5 24.0L74.3 22.5L76.4 21.5L78.7 21.0L81.1 21.2L83.3 22.0L85.4 23.1L87.5 24.1L89.6 25.2L91.7 26.3L93.5 27.7L94.9 29.6L95.7 31.8L96.0 34.1L95.6 36.4L94.8 38.7L94.0 40.8L93.2 43.0L92.3 45.2L91.5 47.4L90.5 49.6L89.1 51.5L87.3 52.9L85.1 53.9L82.8 54.3Z"},{"id":"sierra","name":"Sierra Alta","km":"1,977 m","turns":12,"climb":"51 m de desnivel","note":"Carretera angosta de montaña.","map":"M72.6 70.0L71.1 70.0L69.6 70.0L68.1 70.0L66.6 70.0L65.1 70.0L63.6 70.0L62.1 70.0L60.6 70.0L59.1 70.0L57.6 70.0L56.2 70.0L54.7 70.0L53.2 70.0L51.7 70.0L50.2 70.0L48.7 70.0L47.2 70.0L45.7 70.0L44.2 70.0L42.7 70.0L41.2 70.0L39.7 70.0L38.2 70.0L36.7 70.0L35.2 70.0L33.7 70.0L32.2 70.0L30.8 70.0L29.3 70.0L27.8 70.0L26.3 70.0L24.8 70.0L23.3 70.0L21.8 69.9L20.3 69.7L18.9 69.2L17.6 68.6L16.3 67.8L15.1 66.9L13.8 66.1L12.6 65.3L11.3 64.4L10.2 63.5L9.2 62.3L8.6 61.0L8.3 59.5L8.3 58.0L8.6 56.6L9.2 55.2L10.1 54.0L11.3 53.1L12.6 52.4L14.0 52.0L15.5 51.7L17.0 51.5L18.4 50.9L19.5 50.0L20.4 48.8L20.8 47.3L20.8 45.8L20.3 44.4L19.4 43.2L18.2 42.3L16.9 41.7L15.6 41.0L14.2 40.3L12.9 39.6L11.6 38.9L10.3 38.2L8.9 37.6L7.6 36.9L6.4 36.0L5.4 34.9L4.7 33.6L4.3 32.1L4.4 30.6L4.7 29.2L5.5 27.9L6.3 26.7L7.2 25.5L8.0 24.2L8.9 23.0L9.8 21.8L10.6 20.6L11.5 19.3L12.4 18.2L13.5 17.1L14.6 16.2L15.9 15.4L17.3 14.8L18.7 14.4L20.2 14.1L21.7 14.0L23.2 14.1L24.6 14.3L26.1 14.7L27.4 15.3L28.7 16.0L30.1 16.7L31.4 17.5L32.7 18.2L34.0 18.9L35.3 19.6L36.6 20.3L38.0 20.8L39.5 21.0L41.0 20.9L42.4 20.4L43.7 19.7L44.8 18.7L45.9 17.6L46.9 16.5L47.9 15.4L48.9 14.3L49.9 13.2L50.9 12.1L51.9 11.0L52.9 9.9L53.9 8.8L54.9 7.7L55.9 6.6L57.1 5.7L58.4 4.9L59.8 4.4L61.2 4.1L62.7 4.0L64.2 4.1L65.7 4.5L67.1 5.0L68.4 5.7L69.7 6.4L71.0 7.1L72.4 7.8L73.7 8.5L75.0 9.1L76.4 9.8L77.7 10.5L79.0 11.2L80.3 11.9L81.5 12.8L82.6 13.8L83.4 15.1L84.1 16.4L84.5 17.8L84.7 19.3L84.6 20.8L84.3 22.3L83.8 23.7L83.0 25.0L82.1 26.1L80.9 27.1L79.6 27.9L78.3 28.6L77.1 29.3L76.0 30.4L75.2 31.6L74.8 33.1L74.8 34.6L75.3 36.0L76.0 37.2L77.2 38.2L78.5 38.9L79.9 39.4L81.3 40.0L82.7 40.5L84.1 41.0L85.5 41.6L86.9 42.1L88.3 42.6L89.7 43.1L91.1 43.7L92.4 44.4L93.5 45.4L94.4 46.6L95.1 47.9L95.5 49.3L95.7 50.8L95.5 52.3L95.1 53.7L94.4 55.0L93.5 56.3L92.7 57.5L91.8 58.7L91.0 60.0L90.1 61.2L89.2 62.4L88.1 63.4L86.9 64.3L85.6 65.0L84.3 65.6L82.9 66.2L81.5 66.9L80.2 67.5L78.8 68.1L77.4 68.7L76.1 69.3L74.7 69.8L73.2 70.0Z"}];
