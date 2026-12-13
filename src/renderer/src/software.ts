import * as T from 'three'

// Offline preview for machines without a WebGL2 device. Draw the same OBJ8
// geometry with a depth buffer, perspective-correct UVs and diffuse sunlight.
export class SoftwarePreview {
  readonly domElement=document.createElement('canvas')
  private textures=new WeakMap<HTMLImageElement,ImageData>()
  setPixelRatio() {}
  setSize(width:number,height:number) {
    const scale=Math.min(1,1440/width,900/height)
    this.domElement.width=Math.max(1,Math.round(width*scale))
    this.domElement.height=Math.max(1,Math.round(height*scale))
    this.domElement.style.width='100%'
    this.domElement.style.height='100%'
  }
  private pixels(image:HTMLImageElement) {
    if(!this.textures.has(image)) {
      const c=document.createElement('canvas')
      c.width=image.width
      c.height=image.height
      const context=c.getContext('2d')!
      context.drawImage(image,0,0)
      this.textures.set(image,context.getImageData(0,0,c.width,c.height))
    }
    return this.textures.get(image)!
  }
  render(scene:T.Scene,camera:T.PerspectiveCamera) {
    const {width:w,height:h}=this.domElement
    const ctx=this.domElement.getContext('2d')!
    const frame=ctx.createImageData(w,h)
    const depth=new Float32Array(w*h)
    camera.updateMatrixWorld()
    const matrix=new T.Matrix4().multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse)
    const vertex=new T.Vector4()
    for(const obj of scene.children) {
      if(!(obj instanceof T.Mesh) || !obj.visible)continue
      const {position:p,normal:n,uv}=obj.geometry.attributes
      const ids=obj.geometry.index.array
      const image=obj.material.map?.image
      const tex=image?this.pixels(image):undefined
      const x=new Float32Array(p.count),y=new Float32Array(p.count),q=new Float32Array(p.count)
      const light=new Float32Array(p.count)
      for(let i=0;i<p.count;i++) {
        vertex.set(p.getX(i),p.getY(i),p.getZ(i),1).applyMatrix4(matrix)
        if(vertex.w<camera.near)continue
        q[i]=1/vertex.w
        x[i]=(1+vertex.x*q[i])*w*.5
        y[i]=(1-vertex.y*q[i])*h*.5
        light[i]=.73+.36*Math.max(0,n.getY(i)*.8-n.getX(i)*.52-n.getZ(i)*.3)
      }
      for(let i=0;i<ids.length;i+=3) {
        const a=ids[i],b=ids[i+1],c=ids[i+2]
        if(!q[a]||!q[b]||!q[c])continue
        const ax=x[a]-x[c],ay=y[a]-y[c],bx=x[b]-x[c],by=y[b]-y[c]
        const area=ax*by-ay*bx
        if(area>=-1e-6)continue
        const left=Math.max(0,Math.floor(Math.min(x[a],x[b],x[c])))
        const right=Math.min(w-1,Math.ceil(Math.max(x[a],x[b],x[c])))
        const top=Math.max(0,Math.floor(Math.min(y[a],y[b],y[c])))
        const bottom=Math.min(h-1,Math.ceil(Math.max(y[a],y[b],y[c])))
        for(let row=top;row<=bottom;row++)for(let col=left;col<=right;col++){
          const dx=col+.5-x[c],dy=row+.5-y[c]
          const u=(dx*by-dy*bx)/area,v=(ax*dy-ay*dx)/area,t=1-u-v
          if(u<0||v<0||t<0)continue
          const d=u*q[a]+v*q[b]+t*q[c],pixel=row*w+col
          if(d<=depth[pixel])continue
          depth[pixel]=d
          const blend=(arr:ArrayLike<number>,stride=1,offset=0)=>
            (u*q[a]*arr[a*stride+offset]+v*q[b]*arr[b*stride+offset]+t*q[c]*arr[c*stride+offset])/d
          const factor=blend(light)
          const index=4*pixel
          if(tex) {
            const sample=(s:number,size:number)=>Math.min(size-1,Math.max(0,Math.floor(s*size)))
            const k=4*(sample(blend(uv.array,2),tex.width)+tex.width*sample(1-blend(uv.array,2,1),tex.height))
            for(let j=0;j<3;j++)frame.data[index+j]=tex.data[k+j]*factor
          } else {
            for(let j=0;j<3;j++)frame.data[index+j]=frame.data[index+j]*.38+[42,85,116][j]*factor
          }
          frame.data[index+3]=255
        }
      }
    }
    ctx.putImageData(frame,0,0)
  }
  dispose(){this.textures=new WeakMap()}
}
