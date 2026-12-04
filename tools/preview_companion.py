"""Preview the actual reference animation exports and fixed-text auditions."""
import argparse
from pathlib import Path



def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    html = '''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Whale companion preview</title>
<style>*{box-sizing:border-box}body{margin:0;background:#dceaf2;color:#294461;font:16px system-ui,"Noto Sans CJK SC",sans-serif}main{max-width:900px;margin:40px auto;padding:24px}h1{font-size:25px}p{line-height:1.7}.layout{display:flex;gap:48px;align-items:start;flex-wrap:wrap}.device{border:10px solid #294461;border-radius:20px;box-shadow:0 20px 50px #29446124}.screen{width:240px;height:320px;position:relative;background:#f3f6f8;overflow:hidden}.top{height:26px;padding:4px 10px;font-size:12px;display:flex;justify-content:space-between;border-bottom:1px solid #d5e8f5}.state{font-size:15px;position:absolute;top:30px;width:100%;text-align:center}.art{position:absolute;left:48px;top:48px;width:144px;height:168px;}.shadow{position:absolute;top:210px;left:74px;width:92px;height:8px;border-radius:50%;background:#c8e3f1}.timer{position:absolute;top:213px;width:100%;text-align:center;font-size:12px;color:#4b7691}.subtitle{position:absolute;left:9px;right:9px;top:234px;height:70px;max-height:70px;overflow:hidden;border:1px solid #cfdfed;background:#fff;border-radius:9px;padding:7px 9px;font-size:13px;line-height:18px}.hint{position:absolute;bottom:8px;width:100%;text-align:center;font-size:11px;color:#5b7c94}.controls{max-width:430px}button{padding:10px 14px;margin:0 6px 10px 0;border:1px solid #aec9dc;border-radius:9px;background:white;color:#294461;cursor:pointer}button.active{background:#294461;color:white}audio{display:block;width:100%;margin:5px 0 18px}small{color:#58758c}.mouth{display:none}.speaking .mouth{display:block;animation:talk .36s steps(2) infinite}.blink{animation:blink 4s steps(1) infinite}.thinking .art{animation:thinking .8s steps(2) infinite}.error .state{color:#bd5265}@keyframes breathe{50%{transform:translateY(-2px)}}@keyframes blink{0%,94%,100%{opacity:1}95%,99%{opacity:0}}@keyframes talk{50%{opacity:0}}@keyframes thinking{50%{transform:translateY(-3px)}}
</style><main><h1>原项目鲸鱼娘 · 问答界面预览</h1><p>使用原项目角色素材转换后的动画帧，不再重画人物。透明角色上不再显示常驻介绍与操作文字；下方仅保留当前对话，网络与电量为示意值。</p><div class="layout"><div class="device"><div class="screen" id="screen"><div class="top"><span>Wi-Fi · WHALE</span><span>▰ 86%</span></div><div class="state" id="state">就绪</div><img id="pet" class="art" src="reference-rendered-alpha/idle.png" alt="鲸鱼娘动画"><div class="subtitle" id="subtitle">你好呀，今天想聊些什么？</div></div></div><div class="controls"><h2>预览状态</h2><div id="buttons"></div><p id="explain">这是桌面预览，按钮不会发起 API 请求。</p><h2>同一句中文 · 音色与表达比较</h2><small>下面声音由 AI 生成。设备扬声器的听感可能有所不同。</small>AUDIOS<p>实机预计保留：网络／电量、录音计时、最近回答、音色设置。当前固件中的 60 秒录音上限仍需手动按 OK 提交。</p></div></div><p><small>角色素材：PC2005-cloud/dsh-pet；角色原型：@上善无形；鲸鱼娘设计：@ZipZipPipe。素材 CC BY-NC-SA 4.0，转换用于个人非商业设备。</small></p></main><script>
const states=[['idle','待机','就绪','你的随身鲸鱼助手','你好呀，今天想聊些什么？','OK 说话 · ↑↓ 音量 · 长按设置'],['listening','聆听','正在听你说','00:12 / 01:00','请继续，说完后按 OK 提交。','OK 提交 · 最长 60 秒'],['thinking','思考','正在想一想','● ● ●','问题已提交，正在等待回答。','OK 取消'],['speaking','回答','正在回答','AI 生成语音','鲸鱼不是鱼，是生活在海洋里的哺乳动物。','OK 停止播报 · ↑↓ 音量'],['error','错误','需要再试一次','!','没有收到录音，请按 OK 后说话，再按 OK 提交。','OK 重新提问']];let active=0;function show(i){active=i;let s=states[i];let clip=['idle','idle','cube','happy','alert'][i];document.getElementById('pet').src='reference-rendered-alpha/'+clip+'.png';document.getElementById('screen').className='screen '+s[0];for(let [id,v]of [['state',s[0]==='listening'?s[2]+' 00:12':s[2]],['subtitle',s[4]]])document.getElementById(id).textContent=v;document.querySelectorAll('button').forEach((b,j)=>b.classList.toggle('active',i===j));}states.forEach((s,i)=>{let b=document.createElement('button');b.textContent=s[1];b.onclick=()=>show(i);document.getElementById('buttons').append(b)});show(0);
</script></html>'''
    audios = ''.join(f'<p>{v} · {label}</p><audio controls preload="none" src="{folder}/{v}.wav"></audio>' for folder,label,voices in [('voice-samples','自然表达',('marin','coral','shimmer')),('voice-bright','明亮温柔表达',('coral','shimmer','sage'))] for v in voices)
    args.output.write_text(html.replace('AUDIOS', audios))
    print(args.output)


if __name__ == '__main__':
    main()
