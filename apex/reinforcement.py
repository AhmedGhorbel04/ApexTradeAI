"""Protocol Y. Isolated CPU benchmark, never imported by the paper worker."""
from importlib.metadata import version
from statistics import mean
import time

import numpy as np

from .agent_lab import episode,reward
from .archive import HOUR,PAGE,digest
from .catalog import candidate,inventory
from .challengers import checkpoint
from .continuity import valid_path
from .features import features
from .forecast import read,save
from .market import PAIRS,Spot,candle,symbol
from .opportunity_study import END,FIRST,guard
from .storage import Storage,configure

WINDOWS = {"Y1":1598918400000,"Y2":1614556800000}
AGENTS = ("ppo","dqn","sac")
VERSIONS = {"torch":"2.16.0","stable-baselines3":"2.9.2","gymnasium":"1.4.0"}


def checked(raw,start,count):
    result = [list(candle(r)) for r in raw]
    times = [r[0] for r in result]
    if (times!=sorted(set(times)) or any((t-start)%HOUR or
            not start<=t<start+HOUR*count for t in times)):
        raise ValueError("Invalid episode timestamps")
    return result


def partition(raw,start):
    if not isinstance(raw,list) or len(raw)>PAGE:
        raise ValueError("Unexpected page")
    rows = checked(raw,start,PAGE)
    bad = {r[0]:r[6] for r in raw if r[6]!=r[0]+HOUR-1}
    return [r for r in rows if r[0] not in bad],list(map(list,bad.items()))


def archive(store,key,feed=None):
    start = WINDOWS[key]
    root = valid_path(store.data/"y-study")
    root.mkdir(exist_ok=True)
    seal = valid_path(root/(key+".json"))
    data,missing = {},{}
    for p,pair in enumerate(PAIRS):
        rows = []
        for i in range(0,END,PAGE):
            first = start+i*HOUR
            page = valid_path(root/f"{first}-{p}.json")
            if not page.exists():
                if seal.exists() or not feed or feed.cutoff()<start+END*HOUR:
                    raise ValueError("Missing Y page")
                guard(store)
                raw = feed._get(feed._exchange.publicGetKlines,dict(
                    symbol=symbol(pair),interval="1h",startTime=first,
                    endTime=first+PAGE*HOUR-1,limit=PAGE))
                part,rejected = partition(raw,first)
                if rejected:
                    save(valid_path(root/f"{first}-{p}-excluded.json"),rejected)
                if not part:
                    raise ValueError("Empty Y page")
                save(page,part)
            rows.extend(checked(read(page),first,PAGE))
        data[pair] = rows
        missing[pair] = sorted(set(range(start,start+END*HOUR,HOUR))-{r[0] for r in rows})
    info = dict(start=start,missing=missing,source=digest(data))
    if seal.exists():
        if read(seal)!=info:
            raise ValueError("Changed Y archive")
    else:
        save(seal,info)
    if any(len(v)>.05*END for v in missing.values()):
        raise ValueError("Insufficient coverage")
    return data,info


def collect():
    configure()
    store = Storage()
    with store.lock("allocation"):
        feed = Spot(store)
        for key in WINDOWS:
            print(key,archive(store,key,feed)[1])


def split(data,start,pair):
    own,peer = [{(r[0]-start)//HOUR:r for r in data[k]} for k in
                (pair,PAIRS[1-PAIRS.index(pair)])]
    def samples(first,end):
        out = []
        for i in range(first,end-13,14):
            indices = range(i-48,i+14)
            if all(t in own and t in peer for t in indices):
                window = [own[t] for t in indices]
                x = features(window[:49],[peer[t] for t in range(i-48,i+1)],48)[0]
                out.append((i,x,window))
        if len(out)<2:
            raise ValueError("Insufficient episodes")
        return out
    return samples(48,960),samples(FIRST,END)


def normalized(train,test):
    a,b = [np.array([x for _,x,_ in part]) for part in (train,test)]
    mu,sd = a.mean(axis=0),a.std(axis=0)
    out = [((x-mu)/np.maximum(sd,1e-8)).astype(np.float32) for x in (a,b)]
    if not all(np.isfinite(x).all() for x in out):
        raise ValueError("Invalid observations")
    return out


def request(action,continuous):
    x = float(np.asarray(action).item())
    if not 0<=x<=1 or (not continuous and x not in (0,1)):
        raise ValueError("Invalid policy output")
    return x>=.55


def fit(name,pair,train,test):
    import gymnasium as gym
    from stable_baselines3 import DQN,PPO,SAC

    x,z = normalized(train,test)
    continuous = name=="sac"
    n = len(x)

    class Market(gym.Env):
        observation_space = gym.spaces.Box(-np.inf,np.inf,(x.shape[1],),np.float32)
        action_space = gym.spaces.Box(0.,1.,(1,),np.float32) if continuous else gym.spaces.Discrete(2)
        cursor = 0

        def reset(self,*,seed=None,options=None):
            super().reset(seed=seed)
            return x[self.cursor%n].copy(),{}

        def step(self,action):
            take = request(action,continuous)
            value = reward(episode(pair,train[self.cursor][2],48,take))
            self.cursor += 1
            return np.zeros_like(x[0]),value,True,False,{}

    env = Market()
    kwargs = dict(policy="MlpPolicy",env=env,seed=42,device="cpu",policy_kwargs=dict(net_arch=[16]))
    if name=="ppo":
        model = PPO(**kwargs,n_steps=n,batch_size=n,n_epochs=2)
    else:
        model = {"sac":SAC,"dqn":DQN}[name](**kwargs,buffer_size=128,learning_starts=16,
                    train_freq=1,gradient_steps=1)
    model.learn(total_timesteps=n)
    if env.cursor!=n:
        raise ValueError("Unexpected training length")
    return [request(a,continuous) for a in model.predict(z,deterministic=True)[0]]


def score(pair,test,actions,cost):
    seq = [episode(pair,row,48,take,cost)
           for (_,_,row),take in zip(test,actions,strict=True)]
    return dict(net=mean(r["net"] for r in seq),reward=mean(map(reward,seq)),
                drawdown=max(r["drawdown"] for r in seq),
                turnover=mean(r["turnover"] for r in seq),
                trades=sum(r["completed_trades"] for r in seq),
                unresolved=sum(r["unresolved"] for r in seq))


def trial(pair,name,train,test):
    start = time.perf_counter()
    actions = fit(name,pair,train,test) if name in AGENTS else [name=="long"]*len(test)
    return dict(train=len(train),hours=[i for i,_,_ in test],actions=actions,
                seconds=time.perf_counter()-start,
                base=score(pair,test,actions,1),stress=score(pair,test,actions,2),approved=False)


SOURCES = {"Y1":"3f8b41aa31ea98b29e033c5ab144f33f23801dbdce5ab19ba9253398b36ee0ca",
           "Y2":"830d7e3a0d182285deebac158a6a660373d36480d0aa205721c93654d84fd855"}


def study(store,*,verify=True):
    from .research_queue import available
    if not verify and (any(version(k)!=v for k,v in VERSIONS.items()) or available()<2*1024**3):
        raise ValueError("Unexpected framework or low memory")
    with store.lock("allocation"):
        inventory(store)
        result = {}
        for key,first in WINDOWS.items():
            data,info = archive(store,key)
            if info["source"]!=SOURCES[key]:
                raise ValueError("Unexpected evidence")
            trials = result[key] = []
            transfer = "Predeclared independent Y2 transfer without agent selection." if key=="Y2" else ""
            for pair in PAIRS:
                train,test = split(data,first,pair)
                for name in ("cash","long",*AGENTS):
                    guard(store)
                    cfg = candidate(pair,40,dict(method=name,versions=VERSIONS,features=15,
                                    stride=14,embargo=24,hidden=16,seed=42,threshold=.55))
                    def calculate():
                        if verify:
                            raise ValueError("Missing Y receipt")
                        return trial(pair,name,train,test)
                    item = checkpoint(store,key,info["source"],cfg,calculate,transfer=transfer)
                    if (item["train"]!=len(train) or item["hours"]!=[i for i,_,_ in test]
                            or item["approved"] is not False or any(
                            score(pair,test,item["actions"],k)!=item[tag]
                            for k,tag in enumerate(("base","stress"),1))):
                        raise ValueError("Y replay mismatch")
                    trials.append(item)
        print(digest(result))
        return result
