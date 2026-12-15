export type Sample = [
  second: number,
  east: number,
  north: number,
  altitude: number,
  bank: number,
  speed: number,
  climb: number,
]
export interface Flight {
  scenario: { name: string; end: number }
  aircraft: string
  source: string
  samples: Sample[]
}
export interface Asset {
  name: string
  obj: string
  texture: Uint8Array
  finish?: Uint8Array
}
export interface Setup {
  acf:'JS3'|'JS3_RES'|'ASK21'
  site:'YPAD'|'LIMW'
  start:'runway'|'air'
  thermal:number
  water?:number
  weather:'vfr_few_clouds'|'vfr_scattered'
}
export interface API {
  terrain(site:Setup['site']):Promise<import('./lift').Terrain|null>
  weather():Promise<{speed:number;from:number;altitudes:number[];temperatures:number[];vertical:number}|null>
  setDay(day:import('./sky').Day|null):Promise<void>
  changeHints(mode:number):Promise<void>
  field():Promise<void>
  mirror(on:boolean):Promise<string>
  region(site:Setup['site'],download?:boolean):Promise<import('./task').Region|null>
  task(points:import('./task').Turn[]):Promise<string>
  versions(action:string,source?:string):Promise<{app:string;repo:string;xc:string;windows:boolean;custom:boolean;latest?:string;newer?:boolean}>
  controls(action:string):Promise<void>
  status():Promise<{glider:boolean;time:number;bank:number;mass:number;sky?:import('./sky').Sky|null;name:string;paused:boolean;ias:number;alt:number;te:number;visible:number|null;active:number|null;mast:number|null;dcu:number;soc:number;kw:number;lat:number;lon:number;track:number;cell:{lat:number;lon:number}|null;cells:import('./task').Geo[];version:number;ceiling:number|null;field:boolean|null}>
  launch(settings:Setup):Promise<boolean>
  assist(mode:number):Promise<void>
  custom():Promise<string>
  replay(): Promise<Flight>
  model(): Promise<Asset[]>
  reveal(): Promise<string>
  exportAircraft(): Promise<string>
  manageAircraft(): Promise<string>
  manageWeather(): Promise<string>
  xcsoar(launch: boolean): Promise<string>
}
declare global {
  interface Window {
    lab: API
  }
}
