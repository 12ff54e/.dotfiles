" overall appearance
set laststatus=2
set showtabline=2
syntax on
set number relativenumber
highlight LineNr ctermfg=darkgrey
set cursorline
highlight clear CursorLine
highlight CursorLineNR cterm=bold
highlight Comment ctermfg=gray

" indentation
set tabstop=4
set shiftwidth=4
set expandtab
set autoindent
autocmd FileType make setlocal noexpandtab

" gitgutter
" https://github.com/airblade/vim-gitgutter
set signcolumn=yes
highlight clear SignColumn
highlight GitGutterAdd guifg=#009900 ctermfg=2
highlight GitGutterChange guifg=#bbbb00 ctermfg=3
highlight GitGutterDelete guifg=#ff2222 ctermfg=1
set updatetime=200

function! GitStatus()
    try
        let [a,m,r] = GitGutterGetHunkSummary()
        if max([a, m, r]) == 0
            return ""
        else
            return printf('[+%d ~%d -%d]', a, m, r)
        endif
    catch /^Vim\%((\a\+)\)\=:E117:/
        return ""
    endtry
endfunction

" highlight trailing spaces
highlight exws ctermbg=red guibg=red
match exws /\s\+$/
autocmd BufWinEnter * match exws /\s\+$/
autocmd InsertEnter * match exws /\s\+\%#\@<!$/
autocmd InsertLeave * match exws /\s\+$/
autocmd BufWinLeave * call clearmatches()

" format code on save
function FormatBufferWithClangFormat()
  if executable("clang-format") && &modified && !empty(findfile('.clang-format', expand('%:p:h') . ';'))
    let cursor_pos = getpos('.')
    :%!clang-format -assume-filename %
    call setpos('.', cursor_pos)
  endif
endfunction

autocmd BufWritePre *.h,*.hpp,*.c,*.cpp :call FormatBufferWithClangFormat()

set tags=~/.vim/cpp_tags,./tags,./../tags,./*/tags

" shortcuts
nnoremap <silent> <C-J> ddp
nnoremap <silent> <C-K> dd2kp

set statusline=%<%h%w%m%r%-16.{GitStatus()}%=[0x%04.B][%.30t]%y\ %-14.(%l/%L,%c%V%)\ %P

runtime! ftplugin/man.vim
set wildmenu
set wildoptions=pum

" Language specific commands
autocmd FileType fortran setlocal sw=2 ts=2 ignorecase

" vimdiff colors
hi DiffAdd    cterm=none ctermfg=none ctermbg=022
hi DiffChange cterm=none ctermfg=187  ctermbg=053
hi DiffDelete cterm=bold ctermfg=210  ctermbg=052
hi DiffText   cterm=none ctermfg=none ctermbg=none
