"""
keratitis_training_v1.py
Python 3.9 compatible training script (supports EfficientNet-B0/B3 via timm).
Full-training mode (all layers trainable).
"""

import argparse
import os
import random
import shutil
import time
import warnings
from PIL import Image
import pickle

import torch
import torch.nn as nn
import torch.optim as optim
import torch.backends.cudnn as cudnn
import torchvision.transforms as transforms
import torchvision.datasets as datasets
import torchvision.models as models
from torchvision.datasets.folder import has_file_allowed_extension, IMG_EXTENSIONS

# timm for EfficientNet
try:
    import timm
except Exception as e:
    raise ImportError("timm is required for EfficientNet models. Install with: pip install timm") from e

warnings.filterwarnings("ignore")

parser = argparse.ArgumentParser(description='Keratitis - Full Training (Py39)')
parser.add_argument('--data', metavar='DIR', default='./data',
                    help='path to dataset root (should contain train1/ val1/ subfolders)')
parser.add_argument('-a', '--arch', metavar='ARCH', default='densenet121',
                    choices=['densenet121', 'resnet50', 'inception_v3', 'alexnet', 'efficientnet_b0', 'efficientnet_b3'],
                    help='model architecture')
parser.add_argument('-j', '--workers', default=4, type=int,
                    help='number of data loading workers (default: 4)')
parser.add_argument('--epochs', default=80, type=int, metavar='N',
                    help='number of total epochs to run')
parser.add_argument('--start-epoch', default=0, type=int,
                    help='manual epoch number (useful on restarts)')
parser.add_argument('-b', '--batch-size', default=64, type=int,
                    help='mini-batch size (default: 64)')
parser.add_argument('--lr', '--learning-rate', default=0.001, type=float, dest='lr',
                    help='initial learning rate')
parser.add_argument('--momentum', default=0.9, type=float,
                    help='momentum')
parser.add_argument('--wd', '--weight-decay', default=5e-5, type=float, dest='weight_decay',
                    help='weight decay (default: 5e-5)')
parser.add_argument('-p', '--print-freq', default=20, type=int,
                    help='print frequency (default: 20)')
parser.add_argument('--resume', default='', type=str, metavar='PATH',
                    help='path to latest checkpoint (default: none)')
parser.add_argument('--evaluate', dest='evaluate', action='store_true',
                    help='evaluate only')
parser.add_argument('--seed', default=None, type=int,
                    help='seed for initializing training.')
parser.add_argument('--image-size', default=None, type=int,
                    help='override default image input size')
parser.add_argument('--advprop', action='store_true', help='use advprop normalization (efficientnet advprop)')
parser.add_argument('--save-dir', default='.', help='directory to save checkpoints')

best_acc1 = 0

# Accept a few additional image extensions commonly found in this dataset.
EXTRA_IMG_EXTENSIONS = ('.jfif', '.avif', '.jif')
ALL_IMG_EXTENSIONS = tuple(sorted(set(IMG_EXTENSIONS + EXTRA_IMG_EXTENSIONS)))


def is_allowed_image_file(path):
    return has_file_allowed_extension(path, ALL_IMG_EXTENSIONS)


def main():
    global best_acc1
    args = parser.parse_args()

    if args.seed is not None:
        random.seed(args.seed)
        torch.manual_seed(args.seed)
        cudnn.deterministic = True
        warnings.warn("Seeding will enable cudnn.deterministic and may slow down training")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("Using device:", device)

    cudnn.benchmark = True

    # determine default image size
    if args.arch == 'inception_v3':
        default_image_size = 299
    else:
        default_image_size = 224
    image_size = args.image_size if args.image_size is not None else default_image_size

    # normalization
    if args.advprop:
        normalize = transforms.Lambda(lambda x: x * 2.0 - 1.0)
    else:
        normalize = transforms.Normalize(mean=[0.5765036, 0.34929818, 0.2401832],
                                         std=[0.2179051, 0.19200659, 0.17808074])

    # build model
    print("=> creating model '{}'".format(args.arch))
    model = build_model(args.arch, num_classes=3, pretrained=True)

    # move model to device (and DataParallel if multiple GPUs available)
    if torch.cuda.is_available() and torch.cuda.device_count() > 1:
        print("Multiple GPUs detected - using DataParallel")
        model = nn.DataParallel(model)
    model = model.to(device)

    # Criterion (class weights preserved from original)
    class_weights = torch.tensor([1.5, 1.0, 3.0], dtype=torch.float32).to(device)
    criterion = nn.CrossEntropyLoss(weight=class_weights)

    # Optimizer - full-training (all parameters)
    optimizer = optim.SGD(model.parameters(), lr=args.lr, momentum=args.momentum, weight_decay=args.weight_decay)

    # Optionally resume from a checkpoint
    if args.resume:
        if os.path.isfile(args.resume):
            print("=> loading checkpoint '{}'".format(args.resume))
            checkpoint = torch.load(args.resume, map_location=device)
            args.start_epoch = checkpoint.get('epoch', 0)
            best_acc1 = checkpoint.get('best_acc1', 0)
            state_dict = checkpoint.get('state_dict', checkpoint)
            # handle DataParallel saved / not saved keys
            try:
                model.load_state_dict(state_dict)
            except RuntimeError:
                # try wrapped/unwrapped keys
                new_state = {}
                for k, v in state_dict.items():
                    name = k.replace('module.', '') if k.startswith('module.') else ('module.' + k)
                    new_state[name] = v
                model.load_state_dict(new_state)
            if 'optimizer' in checkpoint:
                optimizer.load_state_dict(checkpoint['optimizer'])
            print("=> loaded checkpoint '{}' (epoch {})".format(args.resume, args.start_epoch))
        else:
            print("=> no checkpoint found at '{}'".format(args.resume))

    # Data loaders
    traindir = os.path.join(args.data, 'train1')
    valdir = os.path.join(args.data, 'val1')

    train_transforms = transforms.Compose([
        transforms.Resize((image_size, image_size), interpolation=Image.BICUBIC),
        transforms.RandomRotation(30),
        transforms.RandomHorizontalFlip(),
        transforms.RandomVerticalFlip(),
        transforms.ToTensor(),
        normalize,
    ])
    val_transforms = transforms.Compose([
        transforms.Resize((image_size, image_size), interpolation=Image.BICUBIC),
        transforms.ToTensor(),
        normalize,
    ])

    train_dataset = datasets.ImageFolder(traindir, transform=train_transforms, is_valid_file=is_allowed_image_file)
    val_dataset = datasets.ImageFolder(valdir, transform=val_transforms, is_valid_file=is_allowed_image_file)

    if len(train_dataset) == 0:
        raise RuntimeError("No training images were loaded. Check --data path and class subfolders.")
    if len(val_dataset) == 0:
        raise RuntimeError("No validation images were loaded. Check --data path and class subfolders.")

    print("Classes:", train_dataset.classes)
    print("Loaded train samples:", len(train_dataset), "from", traindir)
    print("Loaded val samples:", len(val_dataset), "from", valdir)
    train_loader = torch.utils.data.DataLoader(train_dataset, batch_size=args.batch_size,
                                               shuffle=True, num_workers=args.workers, pin_memory=False)
    val_loader = torch.utils.data.DataLoader(val_dataset, batch_size=args.batch_size,
                                             shuffle=False, num_workers=args.workers, pin_memory=False)

    if args.evaluate:
        acc1 = validate(val_loader, model, criterion, device, args)
        print("Validation Acc@1:", acc1)
        return

    for epoch in range(args.start_epoch, args.epochs):
        adjust_learning_rate(optimizer, epoch, args)

        # train for one epoch
        train(train_loader, model, criterion, optimizer, epoch, device, args)

        # evaluate on validation set
        acc1 = validate(val_loader, model, criterion, device, args)

        # remember best acc@1 and save checkpoint
        is_best = acc1 > best_acc1
        best_acc1 = max(acc1, best_acc1)

        pre_name = model_save_prefix(args.arch)
        save_checkpoint({
            'epoch': epoch + 1,
            'arch': args.arch,
            'state_dict': model.state_dict(),
            'best_acc1': best_acc1,
            'optimizer': optimizer.state_dict(),
        }, is_best, pre_name, save_dir=args.save_dir)

    print("Finished Training")


# -------------------------
# helper functions
# -------------------------
def build_model(arch, num_classes=3, pretrained=True):
    arch = arch.lower()
    if arch == 'densenet121':
        model = models.densenet121(pretrained=pretrained)
        num_ftrs = model.classifier.in_features
        model.classifier = nn.Linear(num_ftrs, num_classes)
    elif arch == 'resnet50':
        model = models.resnet50(pretrained=pretrained)
        num_ftrs = model.fc.in_features
        model.fc = nn.Linear(num_ftrs, num_classes)
    elif arch == 'inception_v3':
        model = models.inception_v3(pretrained=pretrained, aux_logits=True)
        num_ftrs = model.fc.in_features
        model.fc = nn.Linear(num_ftrs, num_classes)
        # AuxLogits
        if hasattr(model, 'AuxLogits') and model.AuxLogits is not None:
            model.AuxLogits.fc = nn.Linear(model.AuxLogits.fc.in_features, num_classes)
        model.aux_logits = False
    elif arch == 'alexnet':
        model = models.alexnet(pretrained=pretrained)
        num_ftrs = model.classifier[6].in_features
        model.classifier[6] = nn.Linear(num_ftrs, num_classes)
    elif arch in ('efficientnet_b0', 'efficientnet_b3'):
        # use timm
        model = timm.create_model(arch, pretrained=pretrained, num_classes=num_classes)
    else:
        raise ValueError("Unsupported architecture: {}".format(arch))
    return model


def model_save_prefix(arch):
    if 'alexnet' in arch:
        return './alexnet'
    elif 'inception_v3' in arch:
        return './inception_v3'
    elif 'densenet121' in arch:
        return './densenet121'
    elif 'resnet50' in arch:
        return './resnet50'
    elif 'efficientnet' in arch:
        return './' + arch
    else:
        return './model'


def train(train_loader, model, criterion, optimizer, epoch, device, args):
    batch_time = AverageMeter('Time', ':6.3f')
    data_time = AverageMeter('Data', ':6.3f')
    losses = AverageMeter('Loss', ':.4e')
    top1 = AverageMeter('Acc@1', ':6.2f')
    top2 = AverageMeter('Acc@2', ':6.2f')
    progress = ProgressMeter(len(train_loader), batch_time, data_time, losses, top1, top2,
                             prefix="Epoch: [{}]".format(epoch))

    # switch to train mode
    model.train()

    end = time.time()
    for i, (images, target) in enumerate(train_loader):
        data_time.update(time.time() - end)

        images = images.to(device, non_blocking=True)
        target = target.to(device, non_blocking=True)

        # forward
        output = model(images)
        loss = criterion(output, target)

        # measure accuracy and record loss
        acc1, acc2 = accuracy(output, target, topk=(1, 2))
        losses.update(loss.item(), images.size(0))
        top1.update(acc1[0].item(), images.size(0))
        top2.update(acc2[0].item(), images.size(0))

        # backward
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()

        batch_time.update(time.time() - end)
        end = time.time()

        if i % args.print_freq == 0:
            progress.print(i)


def validate(val_loader, model, criterion, device, args):
    batch_time = AverageMeter('Time', ':6.3f')
    losses = AverageMeter('Loss', ':.4e')
    top1 = AverageMeter('Acc@1', ':6.2f')
    top2 = AverageMeter('Acc@2', ':6.2f')
    progress = ProgressMeter(len(val_loader), batch_time, losses, top1, top2,
                             prefix='Test: ')

    model.eval()
    with torch.no_grad():
        end = time.time()
        for i, (images, target) in enumerate(val_loader):
            images = images.to(device, non_blocking=True)
            target = target.to(device, non_blocking=True)

            output = model(images)
            loss = criterion(output, target)

            acc1, acc2 = accuracy(output, target, topk=(1, 2))
            losses.update(loss.item(), images.size(0))
            top1.update(acc1[0].item(), images.size(0))
            top2.update(acc2[0].item(), images.size(0))

            batch_time.update(time.time() - end)
            end = time.time()

            if i % args.print_freq == 0:
                progress.print(i)

        print(' * Acc@1 {top1.avg:.3f} Acc@2 {top2.avg:.3f}'.format(top1=top1, top2=top2))

    return top1.avg


def save_checkpoint(state, is_best, pre_filename='my_checkpoint.pth.tar', save_dir='.'):
    if not os.path.exists(save_dir):
        os.makedirs(save_dir, exist_ok=True)
    check_filename = os.path.join(save_dir, pre_filename + '_checkpoint.pth.tar')
    best_filename = os.path.join(save_dir, pre_filename + '_model_best.pth.tar')
    torch.save(state, check_filename)
    if is_best:
        shutil.copyfile(check_filename, best_filename)


# Utility classes (same as original)
class AverageMeter(object):
    def __init__(self, name, fmt=':f'):
        self.name = name
        self.fmt = fmt
        self.reset()
    def reset(self):
        self.val = 0
        self.avg = 0
        self.sum = 0
        self.count = 0
    def update(self, val, n=1):
        self.val = val
        self.sum += val * n
        self.count += n
        self.avg = self.sum / self.count
    def __str__(self):
        fmtstr = '{name} {val' + self.fmt + '} ({avg' + self.fmt + '})'
        return fmtstr.format(**self.__dict__)

class ProgressMeter(object):
    def __init__(self, num_batches, *meters, prefix=""):
        self.batch_fmtstr = self._get_batch_fmtstr(num_batches)
        self.meters = meters
        self.prefix = prefix
    def print(self, batch):
        entries = [self.prefix + self.batch_fmtstr.format(batch)]
        entries += [str(meter) for meter in self.meters]
        print('\t'.join(entries))
    def _get_batch_fmtstr(self, num_batches):
        num_digits = len(str(max(1, num_batches)))
        fmt = '{:' + str(num_digits) + 'd}'
        return '[' + fmt + '/' + fmt.format(num_batches) + ']'

def adjust_learning_rate(optimizer, epoch, args):
    # simple LR decay every 20 epochs by 0.1
    if epoch > 0 and (epoch % 20 == 0):
        for param_group in optimizer.param_groups:
            param_group['lr'] = param_group['lr'] * 0.1
            print("Adjusted LR to", param_group['lr'])

def accuracy(output, target, topk=(1,)):
    with torch.no_grad():
        maxk = max(topk)
        batch_size = target.size(0)
        # If fewer classes than requested k, clamp maxk to number of classes
        num_classes = output.size(1)
        if maxk > num_classes:
            maxk = num_classes
        _, pred = output.topk(maxk, 1, True, True)
        pred = pred.t()
        correct = pred.eq(target.view(1, -1).expand_as(pred))
        res = []
        for k in topk:
            k_eff = k if k <= num_classes else num_classes
            correct_k = correct[:k_eff].reshape(-1).float().sum(0, keepdim=True)
            res.append(correct_k.mul_(100.0 / batch_size))
        return res

def model_save_prefix(arch):
    return {
        'densenet121': './densenet121',
        'resnet50': './resnet50',
        'inception_v3': './inception_v3',
        'alexnet': './alexnet',
        'efficientnet_b0': './efficientnet_b0',
        'efficientnet_b3': './efficientnet_b3'
    }.get(arch, './model')

if __name__ == '__main__':
    main()
