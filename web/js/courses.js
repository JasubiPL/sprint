// Pistas con vuelo. Solo datos: vértices [x, y, radio], tramos aéreos y ambiente (js/themes.js).
// Todas comparten la recta de salida, sobre y = 0 y hacia -X, y no se cruzan a sí mismas.
// legs: from [curva, metros después de su salida], to [curva, metros antes de su entrada] o la x donde aterriza en la recta de salida.
// height y gates usan la fracción del tramo (0 = despegue, 1 = aterrizaje); gates suma el desvío lateral.
// base: altura del piso o del agua; top: altura máxima. Alturas en metros sobre el asfalto. lap: vuelta mínima creíble, en segundos; la migración de salas repite este valor y el de laps.
const RISE_AND_DIVE=[[0,3],[.2,58],[.25,58],[.42,-20],[.50,-20],[.71,68],[.75,68],[.94,8],[1,2.2]];
export const AIR_COURSES={
  piloto:{theme:'lago',laps:3,lap:30,base:-40,top:90,grip:1,
    points:[[440,0,110],[-230,0,60],[-262,170,62],[-690,317,115],[-645,520,110],[-340,470,120],[-140,615,115],[125,545,115],[215,345,105],[455,295,115],[560,90,115]],
    legs:[{from:[1,235],to:322,height:RISE_AND_DIVE,gates:[[.085,0],[.18,9],[.275,-10],[.375,8],[.47,-9],[.575,10],[.675,-9],[.785,8],[.885,0]]}]},
  // Calles de noche entre rascacielos. Esquinas de 90 grados y dos vuelos entre torres.
  neon:{theme:'neon',laps:2,lap:60,base:0,top:120,grip:.97,
    points:[[930,0,130],[-330,0,42],[-330,200,36],[-560,200,36],[-560,960,135],[-60,960,135],[-60,330,36],[175,330,36],[175,570,36],[930,570,135]],
    legs:[{from:[2,120],to:[5,150],height:[[0,3],[.16,34],[.34,84],[.42,84],[.64,22],[.76,24],[.86,30],[.95,8],[1,2.2]],gates:[[.12,0],[.25,-8],[.39,9],[.52,-6],[.67,8],[.82,0]]},
      {from:[7,120],to:322,height:[[0,3],[.15,26],[.28,22],[.48,90],[.55,90],[.76,26],[.85,28],[.95,8],[1,2.2]],gates:[[.1,0],[.23,8],[.38,-2],[.53,9],[.67,-2],[.8,7],[.9,0]]}]},
  // Carretera helada con poco agarre, un cañón de hielo y el mar congelado.
  glaciar:{theme:'glaciar',laps:2,lap:65,base:-40,top:95,grip:.86,
    points:[[640,0,120],[-250,0,75],[-400,190,70],[-250,370,60],[-520,520,60],[-1050,470,130],[-1130,850,140],[-690,1010,130],[-330,860,75],[-130,980,65],[40,800,65],[-20,620,70],[180,470,65],[620,620,130],[830,300,130]],
    legs:[{from:[3,110],to:[7,150],height:[[0,3],[.16,38],[.22,38],[.42,-22],[.58,-22],[.76,36],[.84,28],[.95,8],[1,2.2]],gates:[[.1,0],[.21,8],[.33,-2],[.45,9],[.56,-2],[.68,8],[.8,-7],[.9,0]]},
      {from:[11,110],to:322,height:[[0,3],[.18,52],[.25,52],[.48,-20],[.56,-20],[.75,38],[.8,36],[.95,8],[1,2.2]],gates:[[.12,0],[.24,-9],[.36,8],[.48,-8],[.6,9],[.74,-8],[.88,0]]}]},
  // La más larga: tres vuelos entre mesetas, dunas y ruinas.
  desierto:{theme:'desierto',laps:2,lap:68,base:-40,top:95,grip:.95,
    points:[[700,0,120],[-300,0,60],[-420,170,60],[-1000,170,130],[-1180,520,130],[-850,760,130],[-560,640,80],[-420,470,60],[-200,520,60],[-160,980,130],[260,1100,130],[480,860,70],[330,700,55],[480,540,55],[980,580,130],[1010,180,130]],
    legs:[{from:[1,100],to:[5,120],height:[[0,3],[.16,46],[.22,46],[.42,-24],[.58,-24],[.76,36],[.94,8],[1,2.2]],gates:[[.1,0],[.2,8],[.32,-9],[.44,8],[.57,-8],[.7,9],[.83,0]]},
      {from:[7,90],to:[10,110],height:[[0,3],[.25,50],[.38,54],[.58,6],[.68,6],[.82,24],[.94,7],[1,2.2]],gates:[[.16,0],[.32,8],[.48,-9],[.64,8],[.82,0]]},
      {from:[12,120],to:322,height:[[0,3],[.18,62],[.25,62],[.48,-22],[.57,-22],[.76,40],[.94,8],[1,2.2]],gates:[[.1,0],[.21,-8],[.34,9],[.47,-8],[.6,8],[.75,-8],[.88,0]]}]},
};
