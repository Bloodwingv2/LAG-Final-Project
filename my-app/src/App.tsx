import { useState, useEffect, useRef } from 'react';
import { Send, TrendingUp, TrendingDown, DollarSign, Activity, Wallet, Loader2 } from 'lucide-react';
import './App.css';

interface Transaction {
  id: number;
  date: string;
  category: string;
  amount: number;
  description: string;
  type: 'income' | 'expense';
}

interface Message {
  role: 'user' | 'assistant';
  content: string;
}

interface Balance {
  balance: number;
  total_income: number;
  total_expenses: number;
}

interface CategorySummary {
  category: string;
  type: string;
  total: number;
  count: number;
}

function App() {
  const [messages, setMessages] = useState<Message[]>([
    { role: 'assistant', content: 'Hello. I am your Finance Assistant. How can I help you regarding your finances today?' }
  ]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [loadingText, setLoadingText] = useState('Thinking...');
  const [balance, setBalance] = useState<Balance>({ balance: 0, total_income: 0, total_expenses: 0 });
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  const [categories, setCategories] = useState<CategorySummary[]>([]);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  const fetchData = async () => {
    try {
      const balanceRes = await fetch('http://localhost:8000/api/balance');
      const balanceData = await balanceRes.json();
      setBalance(balanceData);

      const txnsRes = await fetch('http://localhost:8000/api/transactions?limit=5');
      const txnsData = await txnsRes.json();
      setTransactions(txnsData);

      const catRes = await fetch('http://localhost:8000/api/summary');
      const catData = await catRes.json();
      setCategories(catData);
    } catch (error) {
      console.error('Error fetching data:', error);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, []);

  const handleSend = async () => {
    if (!input.trim()) return;

    const userMessage = input;
    setInput('');
    setMessages(prev => [...prev, { role: 'user', content: userMessage }]);
    setIsLoading(true);
    setLoadingText('Connecting to Agent...');

    try {
      const response = await fetch('http://localhost:8000/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ message: userMessage }),
      });

      if (!response.body) throw new Error('ReadableStream not yet supported in this browser.');

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let assistantMessage = '';
      let isFirstChunk = true;

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        // Split by newlines as we are sending NDJSON
        const lines = chunk.split('\n').filter(line => line.trim() !== '');

        for (const line of lines) {
          try {
            const event = JSON.parse(line);

            if (event.type === 'status') {
              setLoadingText(event.text);
            } else if (event.type === 'message') {
              assistantMessage = event.text; // For non-streaming text (Wait, we are getting full text content updates or chunks? 
              // LangGraph graph.stream(stream_mode="updates") usually returns the full node output for that step.
              // So event.text is likely the *full* response text so far or the final one.
              // Let's assume it replaces the content.

              if (isFirstChunk) {
                setMessages(prev => [...prev, { role: 'assistant', content: assistantMessage }]);
                isFirstChunk = false;
              } else {
                setMessages(prev => {
                  const newHistory = [...prev];
                  newHistory[newHistory.length - 1] = { role: 'assistant', content: assistantMessage };
                  return newHistory;
                });
              }
            } else if (event.type === 'action') {
              setLoadingText('Updating Records...');
              await fetchData(); // Trigger refresh
            }
          } catch (e) {
            console.error('Error parsing JSON chunk', e);
          }
        }
      }

    } catch (error) {
      console.error('Error sending message:', error);
      setMessages(prev => [...prev, { role: 'assistant', content: 'System Error: Connection lost.' }]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex h-screen w-screen bg-zinc-950 text-zinc-100 overflow-hidden font-sans selection:bg-zinc-800 selection:text-white">
      {/* Sidebar / Dashboard */}
      <div className="w-80 bg-black border-r border-zinc-900 p-6 flex flex-col gap-8 hidden md:flex">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-zinc-900 rounded-lg border border-zinc-800">
            <Wallet className="w-5 h-5 text-zinc-100" />
          </div>
          <div>
            <h1 className="text-sm font-bold tracking-wide uppercase text-zinc-300">
              Finance Agent
            </h1>
            <p className="text-[10px] text-zinc-500 uppercase tracking-wider">v1.2-Agentic</p>
          </div>
        </div>

        {/* Balance Card */}
        <div className="space-y-5">
          <div>
            <p className="text-zinc-500 text-[11px] font-semibold uppercase tracking-widest mb-2">Total Balance</p>
            <h2 className={`text-4xl font-light tracking-tight ${balance.balance >= 0 ? 'text-white' : 'text-red-500'}`}>
              ${balance.balance.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
            </h2>
          </div>

          <div className="grid grid-cols-2 gap-4 pt-5 border-t border-zinc-900">
            <div>
              <p className="text-zinc-600 text-[10px] uppercase font-bold tracking-wider mb-1">Income</p>
              <p className="text-emerald-500 text-sm font-mono flex items-center gap-1.5">
                <TrendingUp size={14} /> ${balance.total_income.toLocaleString()}
              </p>
            </div>
            <div>
              <p className="text-zinc-600 text-[10px] uppercase font-bold tracking-wider mb-1">Expenses</p>
              <p className="text-red-500 text-sm font-mono flex items-center gap-1.5">
                <TrendingDown size={14} /> ${balance.total_expenses.toLocaleString()}
              </p>
            </div>
          </div>
        </div>

        {/* Recent Transactions */}
        <div className="flex-1 overflow-hidden flex flex-col pt-6 border-t border-zinc-900">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-[11px] font-bold text-zinc-500 uppercase tracking-widest flex items-center gap-2">
              <Activity size={12} /> Recent Activity
            </h3>
          </div>

          <div className="flex-1 overflow-y-auto space-y-2 pr-1 scrollbar-thin">
            {transactions.length === 0 ? (
              <p className="text-zinc-700 text-xs text-center py-4">No data available</p>
            ) : (
              transactions.map((txn) => (
                <div key={txn.id} className="group p-3 rounded-lg border border-zinc-900/50 bg-zinc-900/20 hover:bg-zinc-900 hover:border-zinc-800 transition-all cursor-default">
                  <div className="flex justify-between items-start mb-1.5">
                    <span className="text-sm font-medium text-zinc-400 group-hover:text-zinc-200 transition-colors">{txn.category}</span>
                    <span className={`text-sm font-mono ${txn.type === 'income' ? 'text-emerald-500' : 'text-red-500'}`}>
                      {txn.type === 'income' ? '+' : '-'}${txn.amount.toLocaleString()}
                    </span>
                  </div>
                  <div className="flex justify-between items-center text-[10px] text-zinc-600 group-hover:text-zinc-500">
                    <span className="truncate max-w-[120px]">{txn.description || 'No description'}</span>
                    <span>{txn.date.split(' ')[0]}</span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center gap-2 text-zinc-600 text-[10px] uppercase tracking-wider">
          <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse"></div>
          System Operational
        </div>
      </div>

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col relative h-full bg-zinc-950">
        {/* Header (Mobile only) */}
        <div className="md:hidden p-4 bg-zinc-950 border-b border-zinc-900 flex justify-between items-center z-10 sticky top-0">
          <span className="font-bold flex items-center gap-2 text-zinc-100">
            <Wallet size={18} />
          </span>
          <span className={`${balance.balance >= 0 ? 'text-emerald-500' : 'text-red-500'} font-mono font-bold text-sm`}>
            ${balance.balance.toLocaleString()}
          </span>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-3 md:px-0 scrollbar-thin flex flex-col items-center mr-10 relative">

          <div className="w-full max-w-3xl flex-1 py-8 px-4 space-y-6">
            {messages.map((msg, index) => (
              <div
                key={index}
                className={`flex gap-4 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                {/* Avatar for Assistant */}
                {msg.role === 'assistant' && (
                  <div className="w-8 h-8 rounded-full bg-zinc-900 flex items-center justify-center border border-zinc-800 shrink-0 mt-1">
                    <Wallet size={14} className="text-zinc-400" />
                  </div>
                )}

                <div
                  className={`max-w-[85%] md:max-w-[75%] px-5 py-3 rounded-2xl ${msg.role === 'user'
                    ? 'bg-zinc-100 text-zinc-950 rounded-br-sm font-medium shadow-sm'
                    : 'text-zinc-300 border border-zinc-800/50 rounded-bl-sm'
                    }`}
                >
                  <div className="prose prose-invert prose-sm leading-relaxed whitespace-pre-wrap">
                    {msg.content}
                  </div>
                </div>
              </div>
            ))}

            {isLoading && (
              <div className="flex gap-4 justify-start animate-fade-in">
                <div className="w-8 h-8 rounded-full bg-zinc-900 flex items-center justify-center border border-zinc-800 shrink-0 mt-1">
                  <Wallet size={14} className="text-zinc-400" />
                </div>
                <div className="flex items-center gap-3 px-1 py-2">
                  <Loader2 size={16} className="animate-spin text-zinc-500" />
                  <span className="text-sm text-zinc-500 font-medium">{loadingText}</span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} className="h-4" />
          </div>
        </div>

        {/* Input Area */}
        <div className="pb-6 pt-2 px-4 bg-zinc-950">
          <div className="max-w-3xl mx-auto relative flex gap-2 items-end bg-zinc-900/30 p-2 rounded-xl border border-zinc-800 focus-within:border-zinc-700 focus-within:bg-zinc-900/50 transition-all">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyPress}
              placeholder="Ask about your finances..."
              className="w-full bg-transparent text-zinc-200 placeholder-zinc-600 rounded-lg pl-3 py-3 min-h-[44px] max-h-[200px] resize-none focus:outline-none text-sm"
              rows={1}
              style={{ minHeight: '44px' }}
            />
            <button
              onClick={handleSend}
              disabled={isLoading || !input.trim()}
              className="p-2.5 bg-white hover:bg-zinc-200 disabled:opacity-20 disabled:hover:bg-white text-black rounded-lg transition-all duration-200 mb-0.5 shrink-0"
            >
              <Send size={16} strokeWidth={2.5} />
            </button>
          </div>
          <p className="text-center text-zinc-600/50 text-[10px] mt-3 uppercase tracking-widest font-medium">
            Finance Tracker Agent Made by <span className="italic text-blue-100"> Mirang Bhandari </span>
          </p>
        </div>
      </div>
    </div>
  );
}

export default App;
