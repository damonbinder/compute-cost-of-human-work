"""Counts multiply-accumulates (MAC) for the classifier and anomaly-detection networks in
still-images.md. FLOP = 2 x MAC.

Usage: python count_still_images.py --ader PATH_TO_ADER_CHECKOUT --metaformer PATH_TO_METAFORMER_CHECKOUT --out NEW_OUTPUT.csv
(the output path must not exist; keep it outside the folder holding this script)

Dependencies: torch 2.2, torchvision 0.17, timm 1.0, fvcore 0.1.5. The ADer checkout is
https://github.com/zhangzjn/ADer at commit 902937a7ed7fa7689674a4ac9b8fe9a72a40c402; the
MetaFormer checkout is https://github.com/dqshuai/MetaFormer at commit
669bf18c35fdb51e35b0a79fa86224a18cd38ac5.
Models are built without pretrained weights; weights do not change the count.

fvcore counts convolutions, linear layers and matmul/bmm/einsum. It does not count
aten::baddbmm, which is how torch.nn.MultiheadAttention computes its attention scores
in eval mode; a handler for it is added here so that UniAD's attention is included.
fvcore also counts one operation per value passing through a batch-normalization layer in
eval mode (0.2% of the total for the MedMNIST ResNet-18). Biases, activations, pooling and
softmax are left out."""
import argparse, csv, os, sys, importlib, types, collections, collections.abc, warnings, logging
os.environ["TIMM_FUSED_ATTN"] = "0"
warnings.filterwarnings("ignore"); logging.getLogger("fvcore").setLevel(logging.ERROR)
import torch, torchvision, timm
from fvcore.nn import FlopCountAnalysis
from fvcore.nn.jit_handles import get_shape

def baddbmm_flop(inputs, outputs):
    # baddbmm(input, batch1, batch2): batch1 [b,n,m] @ batch2 [b,m,p] -> b*n*m*p MAC
    b, n, m = get_shape(inputs[1]); p = get_shape(inputs[2])[-1]
    return b * n * m * p

def count(model, x):
    model.eval()
    with torch.no_grad():
        fa = FlopCountAnalysis(model, x).set_op_handle("aten::baddbmm", baddbmm_flop)
        fa.unsupported_ops_warnings(False); fa.uncalled_modules_warnings(False)
        macs = fa.total(); un = sorted(k.replace("aten::", "") for k in fa.unsupported_ops())
    return macs, sum(p.numel() for p in model.parameters()), ";".join(un)

def classifiers():
    out = []
    m = torchvision.models.inception_v3(weights=None, aux_logits=True, init_weights=False)
    m.fc = torch.nn.Sequential(torch.nn.Linear(2048, 1024), torch.nn.ReLU(), torch.nn.Linear(1024, 512), torch.nn.ReLU(), torch.nn.Linear(512, 1))
    out.append(("inception_v3 192x256, 1024-512-1 head", m, (3, 192, 256)))
    out.append(("tf_efficientnet_b2 (Noisy Student) 260x260", timm.create_model("tf_efficientnet_b2", pretrained=False), (3, 260, 260)))
    out.append(("resnet152 224x224, 48-class head", torchvision.models.resnet152(weights=None, num_classes=48), (3, 224, 224)))
    out.append(("vit_tiny_patch16_224, 10-class head", timm.create_model("vit_tiny_patch16_224", pretrained=False, num_classes=10), (3, 224, 224)))
    out.append(("MedMNIST ResNet-18 (CIFAR-style) 28x28, 8-class head", medmnist_resnet18(3, 8), (3, 28, 28)))
    return out

def medmnist_resnet18(in_channels, num_classes):
    # ResNet18 of https://github.com/MedMNIST/experiments/blob/70b6b3a7ad7afddff1df2a3b735235830fbdb142/MedMNIST2D/models.py
    # (adapted from kuangliu/pytorch-cifar): 3x3 stride-1 stem, no max-pool, stages at 28, 14, 7, 4.
    nn = torch.nn
    class Block(nn.Module):
        def __init__(self, i, o, s):
            super().__init__()
            self.c1 = nn.Conv2d(i, o, 3, s, 1, bias=False); self.b1 = nn.BatchNorm2d(o)
            self.c2 = nn.Conv2d(o, o, 3, 1, 1, bias=False); self.b2 = nn.BatchNorm2d(o)
            self.sc = nn.Sequential() if (s == 1 and i == o) else nn.Sequential(nn.Conv2d(i, o, 1, s, bias=False), nn.BatchNorm2d(o))
        def forward(self, x):
            y = torch.relu(self.b1(self.c1(x))); y = self.b2(self.c2(y)); return torch.relu(y + self.sc(x))
    class Net(nn.Module):
        def __init__(self):
            super().__init__()
            self.stem = nn.Sequential(nn.Conv2d(in_channels, 64, 3, 1, 1, bias=False), nn.BatchNorm2d(64), nn.ReLU())
            cfg = [(64, 64, 1), (64, 64, 1), (64, 128, 2), (128, 128, 1), (128, 256, 2), (256, 256, 1), (256, 512, 2), (512, 512, 1)]
            self.blocks = nn.Sequential(*[Block(i, o, s) for i, o, s in cfg])
            self.fc = nn.Linear(512, num_classes)
        def forward(self, x):
            return self.fc(torch.flatten(nn.functional.adaptive_avg_pool2d(self.blocks(self.stem(x)), 1), 1))
    return Net()

def uniad(ader):
    for n in ["Iterable", "Sequence", "Mapping"]: setattr(collections, n, getattr(collections.abc, n))
    for n in ["tensorboard", "torch.utils.tensorboard", "tensorboardX"]:
        mod = types.ModuleType(n); mod.SummaryWriter = object; sys.modules[n] = mod
    here = os.getcwd(); sys.path.insert(0, ader); os.chdir(ader)
    import timm.models._helpers as H; H.load_checkpoint = lambda *a, **k: None
    imp = importlib.import_module
    def tolerant(n, *a, **k):
        try: return imp(n, *a, **k)
        except Exception:
            if n.startswith("model"): return None
            raise
    importlib.import_module = tolerant
    import model as M
    importlib.import_module = imp
    M.load_checkpoint = lambda *a, **k: None
    torch.Tensor.cuda = lambda self, *a, **k: self; torch.nn.Module.cuda = lambda self, *a, **k: self
    cfg = importlib.import_module("configs.benchmark.uniad.uniad_256_100e").cfg()
    def clean(ns):
        for k, v in list(vars(ns).items()):
            if isinstance(v, argparse.Namespace): clean(v)
            elif isinstance(v, dict):
                if "pretrained" in v: v["pretrained"] = False
                if "checkpoint_path" in v: v["checkpoint_path"] = ""
    clean(cfg.model)
    net = M.get_model(cfg.model)
    os.chdir(here)
    return ("UniAD (ADer config uniad_256_100e) 256x256", net, (3, 256, 256))

def metaformer(path):
    sys.path.insert(0, path)
    from models import MetaFG as MF
    sys.path.pop(0)
    return ("MetaFormer-0 (MetaFG_0) 384x384, 200-class head, image only", MF.MetaFG_0(img_size=384, num_classes=200), (3, 384, 384))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--ader", required=True); ap.add_argument("--metaformer", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit(f"refusing to overwrite {a.out}")
    rows = []
    for name, m, shape in classifiers() + [metaformer(os.path.abspath(a.metaformer)), uniad(os.path.abspath(a.ader))]:
        macs, params, un = count(m, torch.randn(1, *shape))
        rows.append(dict(network=name, mac=int(macs), flop=int(2 * macs), params=params, uncounted_ops=un))
        print(f"{name:50s} {macs/1e9:9.4f} GMAC {2*macs:.4e} FLOP {params/1e6:8.3f} M params | uncounted: {un}", flush=True)
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
