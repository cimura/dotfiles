" 色をつける
syntax on

" tab補完をbashのようにする
set wildmode=list
set nocompatible
filetype plugin on

set hlsearch!

" Escの2回押しでハイライト消去
nnoremap <Esc><Esc> :nohlsearch<CR><ESC>

set cursorline " カーソルラインをハイライト
set incsearch " インクリメンタルサーチ. １文字入力毎に検索を行う
set whichwrap=b,s,h,l,<,>,[,],~ " カーソルの左右移動で行末から次の行の行頭への移動が可能になる
set showmatch " 括弧の対応関係を一瞬表示する
set number
set relativenumber

"----------------------------------------------------------
" ファイル管理
"----------------------------------------------------------
" バックアップファイルやスワップファイルを作成しない
set nowritebackup
set nobackup
set noswapfile

"----------------------------------------------------------
" マクロおよびキー設定
"----------------------------------------------------------
inoremap jj <Esc> " 入力モード中に素早くjjと入力した場合はESCとみなす
" Ctrl+S を保存に割り当てる（ノーマルモード・インサートモード両方）
nnoremap <C-s> :w<CR>
inoremap <C-s> <Esc>:w<CR>a
vnoremap <C-s> <Esc>:w<CR>gv
" 検索語にジャンプした検索単語を画面中央に持ってくる
nnoremap n nzz
nnoremap N Nzz

