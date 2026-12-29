"""lost20.cjs hang 用：當測試瀏覽器顯示卡程序的上一層（Chrome 的 --gpu-launcher）。收到 SIGUSR1 就只停住它的主執行緒，
看門狗的執行緒照跑，時間到它自己把程序結束掉——跟 12-29 彩排同樣的死法，又不會真的佔住顯示卡。結束碼原樣往上傳"""
import ctypes,os,signal,subprocess,sys,time
LOG=os.environ.get('HOLD_LOG','/dev/null');say=lambda s:open(LOG,'a').write(f'  {time.time()-T:.1f} 秒 {s}\n');T=time.time();want=False
L=ctypes.CDLL(None,use_errno=True);L.ptrace.argtypes=[ctypes.c_long,ctypes.c_long,ctypes.c_void_p,ctypes.c_void_p]
k=subprocess.Popen(sys.argv[1:],close_fds=False)
def on(*_):
    global want;want=True
signal.signal(signal.SIGUSR1,on);signal.signal(signal.SIGTERM,lambda *_:(k.kill(),sys.exit(143)))
def pt(req,what):
    if L.ptrace(req,k.pid,None,None)==-1: say(f'停不住（{what}）：{os.strerror(ctypes.get_errno())}');return False
    return True
while True:
    if want:
        want=False;T=time.time()
        if pt(0x4206,'接上') and pt(0x4207,'停住'): os.waitpid(k.pid,0x40000000);say('主執行緒停住了')
    r,st=os.waitpid(k.pid,os.WNOHANG|0x40000000)
    if r and os.WIFEXITED(st): say(f'自己結束，結束碼 {os.WEXITSTATUS(st)}');os._exit(os.WEXITSTATUS(st))
    if r and os.WIFSIGNALED(st): say(f'被訊號 {os.WTERMSIG(st)} 結束');os.kill(os.getpid(),signal.SIGKILL)
    time.sleep(.05)
