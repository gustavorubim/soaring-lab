import { test } from 'node:test'
import assert from 'node:assert/strict'
import { join } from 'node:path'
import { tmpdir } from 'node:os'
import { mkdir, mkdtemp, readFile, rename, rm, symlink, writeFile } from 'node:fs/promises'
import { createHash } from 'node:crypto'
import { applyInstallation, findRoots, inspect } from '../src/main/installation.ts'

async function fixture(t) {
  const dir=await mkdtemp(join(tmpdir(),'sl-hangar-'))
  t.after(()=>rm(dir,{force:true,recursive:true}))
  const root=join(dir,'sim'),second=join(dir,'second'),source=join(dir,'bundle')
  for(const path of [root,second]) {
    await mkdir(join(path,'Aircraft'),{recursive:true})
    await mkdir(join(path,'Resources'))
    await writeFile(join(path,'X-Plane.exe'),'fake')
  }
  await mkdir(source)
  const files=[]
  for(const path of ['JS3.acf','JS3_RES.acf','skin.png']){
    const data='P acf/_author Soaring Lab\n'+path
    await writeFile(join(source,path),data)
    files.push({path,sha256:createHash('sha256').update(data).digest('hex')})
  }
  const manifest={id:'soaringlab.js3.18',revision:'1',files}
  const scan=()=>inspect(root,manifest)
  const apply=async(action='install')=>applyInstallation(root,source,manifest,action,await scan())
  return {root,source,second,manifest,scan,apply}
}

test('detect multiple roots and install only in the selected simulator',async t=>{
  const {root,source,second,manifest,scan,apply}=await fixture(t)
  assert.deepEqual(await findRoots([root,source,second,root,'']),[root,second])
  await apply()
  assert.deepEqual((await scan()).changed,[])
  assert.equal((await inspect(second,manifest)).installed,false)
})
test('repair keeps additional liveries, saves edits and rolls back both',async t=>{
  const {apply,scan}=await fixture(t)
  const {target}=await apply()
  await mkdir(join(target,'liveries'))
  const custom=join(target,'liveries','custom.png')
  await writeFile(custom,'paint')
  await writeFile(join(target,'skin.png'),'edited')
  await rm(join(target,'JS3.acf'))
  assert.deepEqual((await scan()).changed,['JS3.acf','skin.png'])
  const {backup}=await apply()
  assert.deepEqual((await scan()).changed,[])
  assert.equal(await readFile(custom,'utf8'),'paint')
  assert.equal(await readFile(join(backup,'skin.png'),'utf8'),'edited')
  await apply('restore')
  assert.equal(await readFile(join(target,'skin.png'),'utf8'),'edited')
  assert.equal(await readFile(custom,'utf8'),'paint')
})
test('discover backup after interrupted rename and reverse a removal',async t=>{
  const {apply,scan}=await fixture(t)
  const {target}=await apply()
  const {backups}=await scan()
  await rename(target,join(backups,'JS3-1234567890123-11111111-1111-1111-1111-111111111111'))
  assert.equal((await scan()).installed,false)
  await apply('restore')
  await apply('remove')
  assert.equal((await scan()).installed,false)
  await apply('restore')
  assert.deepEqual((await scan()).changed,[])
})
test('a corrupt download fails before replacing an installed plane',async t=>{
  const {source,apply,scan}=await fixture(t)
  await apply()
  await writeFile(join(source,'JS3.acf'),'corrupt')
  await assert.rejects(apply(),/verification failed/)
  assert.deepEqual((await scan()).changed,[])
  assert.equal((await scan()).latest,undefined)
})
test('refuse unrelated folders and links to a second simulator',async t=>{
  const {second,scan}=await fixture(t)
  const {target}=await scan()
  await mkdir(target,{recursive:true})
  await writeFile(join(target,'JS3.acf'),'other developer')
  await assert.rejects(scan(),/Unrecognized/)
  await symlink(second,join(target,'outside'),process.platform==='win32'?'junction':'dir')
  await assert.rejects(scan(),/Linked/)
})
test('decline path traversal and changes made after scanning',async t=>{
  const {root,source,manifest,scan,apply}=await fixture(t)
  const before=await scan()
  await apply()
  await assert.rejects(applyInstallation(root,source,manifest,'remove',before),/changed/)
  manifest.files[0].path='../file'
  await assert.rejects(scan(),/Invalid bundled/)
})
