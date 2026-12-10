vim.opt.encoding = "utf-8"
vim.opt.number = true
vim.opt.relativenumber = true
vim.opt.expandtab = true
vim.opt.tabstop = 4
vim.opt.shiftwidth = 4
vim.opt.rtp:prepend("~/.config/nvim/lazy/lazy.nvim")
vim.opt.clipboard = 'unnamedplus'

vim.keymap.set('n', '<C-s>', '<cmd>w<CR>')
vim.keymap.set('i', '<C-s>', '<Esc><cmd>w<CR>gi')
vim.keymap.set('v', '<C-s>', '<Esc><cmd>w<CR>gv')

-- ターミナル開いたら insert mode に入る
vim.api.nvim_create_autocmd("TermOpen", {
  pattern = "*",
  callback = function()
    vim.cmd("startinsert")
  end
})

-- 下にターミナルを開く（Ctrl+J）
vim.keymap.set('n', '<C-j>', function()
  vim.cmd("belowright split | terminal")
  vim.cmd("startinsert")
end, { desc = "Open terminal below" })

require("lazy").setup({
  -- 既存のプラグイン
  {
    "nvim-tree/nvim-tree.lua",
    dependencies = { "nvim-tree/nvim-web-devicons" },
    config = function()
      require("nvim-tree").setup()
      vim.keymap.set("n", "<C-n>", ":NvimTreeToggle<CR>")
    end,
  },
  
  -- 補完系
  {
    "hrsh7th/nvim-cmp",
    dependencies = {
      "hrsh7th/cmp-nvim-lsp",
      "hrsh7th/cmp-buffer",
      "L3MON4D3/LuaSnip",
      "saadparwaiz1/cmp_luasnip",
    },
    config = function()
      local cmp = require("cmp")
      local luasnip = require("luasnip")

      cmp.setup({
        snippet = {
          expand = function(args)
            luasnip.lsp_expand(args.body)
          end,
        },
        mapping = cmp.mapping.preset.insert({
          ["<Tab>"] = cmp.mapping.select_next_item(),
          ["<S-Tab>"] = cmp.mapping.select_prev_item(),
          ["<CR>"] = cmp.mapping.confirm({ select = true }),
        }),
        sources = cmp.config.sources({
          { name = "nvim_lsp" },
          { name = "luasnip" },
          { name = "buffer" },
        }),
      })
    end,
  },

  -- LSP クライアント
  {
    "neovim/nvim-lspconfig",
    config = function()
      local lspconfig = require("lspconfig")
      lspconfig.lua_ls.setup({})
    end,
  },

  -- Telescope (snipTUI統合に必要)
  {
    "nvim-telescope/telescope.nvim",
    dependencies = { "nvim-lua/plenary.nvim" },
    config = function()
      require('telescope').setup({})
    end,
  },

 -- snipTUI プラグイン
  {
    -- 実際のプラグインリポジトリに置き換える必要があります
    "cimura/rusip", -- ← これは実際には存在しないので、ローカルパスを使用
    -- ローカル開発の場合：
    dir = "/Users/cimy/coding/project/snipTUI",
    dependencies = { 'nvim-telescope/telescope.nvim' },
    config = function()
      require('sniptui').setup({
        -- snipTUI バイナリのパス
        sniptui_path = '/Users/cimy/coding/project/snipTUI/target/release/snip-tui',
        
        -- デフォルトの検索オプション
        default_opts = {
          language = nil,  -- 現在のファイルタイプを自動使用
          category = nil,
        },
        
        -- キーマッピング (基本機能)
        mappings = {
          search = '<leader>ss',
          telescope = '<leader>st',
          by_language = '<leader>sl',
          by_category = '<leader>sc',
        },
        
        -- デバッグモード（開発時のみ有効化）
        debug = false,
      })
    end,
    keys = {
      -- 基本検索機能（プルダウン付き）
      { '<leader>ss', '<cmd>lua require("sniptui").search_and_insert()<CR>', desc = 'Search snippets (dropdown)' },
      { '<leader>st', '<cmd>lua require("sniptui").telescope()<CR>', desc = 'Telescope snippets' },
      
      -- スニペット作成機能
      { '<leader>sa', mode = 'v', '<cmd>lua require("sniptui").create_snippet_from_selection()<CR>', desc = 'Create snippet from selection' },
      { '<leader>sl', '<cmd>lua require("sniptui").create_snippet_from_line()<CR>', desc = 'Create snippet from current line' },
      
      -- 統計とデバッグ
      { '<leader>sS', '<cmd>lua require("sniptui").show_stats()<CR>', desc = 'Show snippet statistics' },
      { '<leader>sD', '<cmd>lua require("sniptui").debug_info()<CR>', desc = 'Show debug info' },
    }
  },
})
