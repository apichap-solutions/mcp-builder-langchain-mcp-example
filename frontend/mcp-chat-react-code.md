# MCP Chat Interface - Complete React Code

This file contains all the React components and configuration for the MCP chat interface.

## File Structure
```
src/
├── components/
│   ├── ChatInput.tsx
│   ├── Message.tsx
│   ├── MessageList.tsx
│   └── TypingIndicator.tsx
├── pages/
│   └── Index.tsx
├── hooks/
│   └── use-toast.ts
├── index.css
└── main.tsx
```

## Components

### src/components/Message.tsx
```tsx
import { format } from "date-fns";
import { cn } from "@/lib/utils";

export interface MessageProps {
  id: string;
  content: string;
  role: "user" | "assistant";
  timestamp: Date;
}

export const Message = ({ content, role, timestamp }: MessageProps) => {
  const isUser = role === "user";

  return (
    <div
      className={cn(
        "flex w-full mb-4",
        isUser ? "justify-end" : "justify-start"
      )}
    >
      <div
        className={cn(
          "max-w-[80%] rounded-2xl px-4 py-3 shadow-sm",
          "transition-all duration-200 hover:shadow-md",
          isUser
            ? "bg-gradient-primary text-primary-foreground ml-12"
            : "bg-chat-surface border border-border mr-12"
        )}
      >
        <div className="space-y-2">
          <div
            className={cn(
              "text-sm leading-relaxed whitespace-pre-wrap",
              isUser ? "text-primary-foreground" : "text-foreground"
            )}
          >
            {content}
          </div>
          <div
            className={cn(
              "text-xs opacity-70",
              isUser ? "text-primary-foreground" : "text-muted-foreground"
            )}
          >
            {format(timestamp, "HH:mm")}
          </div>
        </div>
      </div>
    </div>
  );
};
```

### src/components/MessageList.tsx
```tsx
import { useEffect, useRef } from "react";
import { Message, MessageProps } from "./Message";

interface MessageListProps {
  messages: MessageProps[];
}

export const MessageList = ({ messages }: MessageListProps) => {
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  if (messages.length === 0) {
    return (
      <div className="flex-1 flex items-center justify-center">
        <div className="text-center space-y-4">
          <div className="w-16 h-16 bg-gradient-primary rounded-full mx-auto flex items-center justify-center">
            <span className="text-2xl">💬</span>
          </div>
          <div>
            <h3 className="text-lg font-semibold text-foreground mb-2">
              Welcome to MCP Chat
            </h3>
            <p className="text-muted-foreground">
              Start a conversation with your Python MCP server
            </p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto px-4 py-6 space-y-4">
      {messages.map((message) => (
        <Message key={message.id} {...message} />
      ))}
      <div ref={messagesEndRef} />
    </div>
  );
};
```

### src/components/ChatInput.tsx
```tsx
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Send, Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";

interface ChatInputProps {
  onSendMessage: (message: string) => void;
  isLoading?: boolean;
  placeholder?: string;
}

export const ChatInput = ({ 
  onSendMessage, 
  isLoading = false,
  placeholder = "Type your message here..." 
}: ChatInputProps) => {
  const [message, setMessage] = useState("");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (message.trim() && !isLoading) {
      onSendMessage(message.trim());
      setMessage("");
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  return (
    <div className="border-t bg-chat-surface backdrop-blur-sm p-4">
      <form onSubmit={handleSubmit} className="max-w-4xl mx-auto">
        <div className="relative flex items-end gap-3">
          <div className="flex-1">
            <Textarea
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={placeholder}
              disabled={isLoading}
              className={cn(
                "min-h-[60px] max-h-[200px] resize-none border-2 rounded-xl",
                "transition-all duration-200 focus:border-primary",
                "bg-chat-surface shadow-sm hover:shadow-md",
                isLoading && "opacity-50"
              )}
            />
          </div>
          <Button
            type="submit"
            disabled={!message.trim() || isLoading}
            className={cn(
              "h-[60px] w-[60px] rounded-xl bg-gradient-primary shadow-lg",
              "hover:shadow-xl transition-all duration-200 hover:scale-105",
              "disabled:opacity-50 disabled:hover:scale-100"
            )}
          >
            {isLoading ? (
              <Loader2 className="h-5 w-5 animate-spin" />
            ) : (
              <Send className="h-5 w-5" />
            )}
          </Button>
        </div>
      </form>
    </div>
  );
};
```

### src/components/TypingIndicator.tsx
```tsx
export const TypingIndicator = () => {
  return (
    <div className="flex items-center space-x-2 p-4 max-w-[80%]">
      <div className="bg-chat-surface border border-border rounded-2xl px-4 py-3 shadow-sm">
        <div className="flex items-center space-x-2">
          <div className="flex space-x-1">
            <div className="w-2 h-2 bg-muted-foreground rounded-full animate-bounce [animation-delay:-0.3s]"></div>
            <div className="w-2 h-2 bg-muted-foreground rounded-full animate-bounce [animation-delay:-0.15s]"></div>
            <div className="w-2 h-2 bg-muted-foreground rounded-full animate-bounce"></div>
          </div>
          <span className="text-sm text-muted-foreground ml-2">MCP Server is typing...</span>
        </div>
      </div>
    </div>
  );
};
```

### src/pages/Index.tsx
```tsx
import { useState } from "react";
import { MessageList } from "@/components/MessageList";
import { ChatInput } from "@/components/ChatInput";
import { TypingIndicator } from "@/components/TypingIndicator";
import { MessageProps } from "@/components/Message";
import { useToast } from "@/hooks/use-toast";

const Index = () => {
  const [messages, setMessages] = useState<MessageProps[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const { toast } = useToast();

  const handleSendMessage = async (content: string) => {
    // Add user message
    const userMessage: MessageProps = {
      id: Date.now().toString(),
      content,
      role: "user",
      timestamp: new Date(),
    };

    setMessages(prev => [...prev, userMessage]);
    setIsLoading(true);

    try {
      // Call your Python MCP server
      const response = await fetch('http://localhost:8000/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ message: content }),
      });

      const data = await response.json();

      const assistantMessage: MessageProps = {
        id: (Date.now() + 1).toString(),
        content: data.response || 'No response from server',
        role: "assistant",
        timestamp: new Date(),
      };

      setMessages(prev => [...prev, assistantMessage]);
    } catch (error) {
      toast({
        title: "Error",
        description: "Failed to send message. Please try again.",
        variant: "destructive",
      });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-chat flex flex-col">
      {/* Header */}
      <header className="border-b bg-chat-surface/80 backdrop-blur-sm px-4 py-3">
        <div className="max-w-4xl mx-auto">
          <h1 className="text-xl font-semibold text-foreground">MCP Chat Interface</h1>
          <p className="text-sm text-muted-foreground">Connected to Python MCP Server</p>
        </div>
      </header>

      {/* Chat Area */}
      <div className="flex-1 flex flex-col max-w-4xl mx-auto w-full">
        <MessageList messages={messages} />
        
        {/* Typing Indicator */}
        {isLoading && (
          <div className="px-4">
            <TypingIndicator />
          </div>
        )}
        
        {/* Input */}
        <ChatInput 
          onSendMessage={handleSendMessage}
          isLoading={isLoading}
          placeholder="Ask your MCP server anything..."
        />
      </div>
    </div>
  );
};

export default Index;
```

## Configuration Files

### src/index.css
```css
@tailwind base;
@tailwind components;
@tailwind utilities;

@layer base {
  :root {
    --background: 220 14% 96%;
    --foreground: 220 9% 9%;
    --card: 0 0% 100%;
    --card-foreground: 220 9% 9%;
    --popover: 0 0% 100%;
    --popover-foreground: 220 9% 9%;
    --primary: 202 83% 41%;
    --primary-foreground: 210 40% 98%;
    --secondary: 220 14% 96%;
    --secondary-foreground: 220 9% 9%;
    --muted: 220 14% 96%;
    --muted-foreground: 220 9% 46%;
    --accent: 220 14% 96%;
    --accent-foreground: 220 9% 9%;
    --destructive: 0 84% 60%;
    --destructive-foreground: 210 40% 98%;
    --border: 220 13% 91%;
    --input: 220 13% 91%;
    --ring: 202 83% 41%;
    --radius: 0.5rem;
    --chart-1: 12 76% 61%;
    --chart-2: 173 58% 39%;
    --chart-3: 197 37% 24%;
    --chart-4: 43 74% 66%;
    --chart-5: 27 87% 67%;

    /* Chat-specific colors */
    --chat-surface: 210 40% 98%;
    --gradient-chat: linear-gradient(135deg, hsl(210, 40%, 98%), hsl(220, 14%, 96%));
    --gradient-primary: linear-gradient(135deg, hsl(202, 83%, 41%), hsl(180, 62%, 45%));
  }

  .dark {
    --background: 220 27% 8%;
    --foreground: 210 40% 98%;
    --card: 220 23% 11%;
    --card-foreground: 210 40% 98%;
    --popover: 220 23% 11%;
    --popover-foreground: 210 40% 98%;
    --primary: 202 83% 51%;
    --primary-foreground: 220 27% 8%;
    --secondary: 220 23% 15%;
    --secondary-foreground: 210 40% 98%;
    --muted: 220 23% 15%;
    --muted-foreground: 220 9% 64%;
    --accent: 220 23% 15%;
    --accent-foreground: 210 40% 98%;
    --destructive: 0 63% 31%;
    --destructive-foreground: 210 40% 98%;
    --border: 220 23% 18%;
    --input: 220 23% 18%;
    --ring: 202 83% 51%;
    --chart-1: 220 70% 50%;
    --chart-2: 160 60% 45%;
    --chart-3: 30 80% 55%;
    --chart-4: 280 65% 60%;
    --chart-5: 340 75% 55%;

    /* Chat-specific colors for dark mode */
    --chat-surface: 220 23% 11%;
    --gradient-chat: linear-gradient(135deg, hsl(220, 27%, 8%), hsl(220, 23%, 11%));
    --gradient-primary: linear-gradient(135deg, hsl(202, 83%, 51%), hsl(180, 62%, 55%));
  }
}

@layer base {
  * {
    @apply border-border;
  }
  body {
    @apply bg-background text-foreground;
  }
}
```

### tailwind.config.ts
```typescript
import type { Config } from "tailwindcss";

const config = {
  darkMode: ["class"],
  content: [
    "./pages/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./app/**/*.{ts,tsx}",
    "./src/**/*.{ts,tsx}",
  ],
  prefix: "",
  theme: {
    container: {
      center: true,
      padding: "2rem",
      screens: {
        "2xl": "1400px",
      },
    },
    extend: {
      colors: {
        border: "hsl(var(--border))",
        input: "hsl(var(--input))",
        ring: "hsl(var(--ring))",
        background: "hsl(var(--background))",
        foreground: "hsl(var(--foreground))",
        primary: {
          DEFAULT: "hsl(var(--primary))",
          foreground: "hsl(var(--primary-foreground))",
        },
        secondary: {
          DEFAULT: "hsl(var(--secondary))",
          foreground: "hsl(var(--secondary-foreground))",
        },
        destructive: {
          DEFAULT: "hsl(var(--destructive))",
          foreground: "hsl(var(--destructive-foreground))",
        },
        muted: {
          DEFAULT: "hsl(var(--muted))",
          foreground: "hsl(var(--muted-foreground))",
        },
        accent: {
          DEFAULT: "hsl(var(--accent))",
          foreground: "hsl(var(--accent-foreground))",
        },
        popover: {
          DEFAULT: "hsl(var(--popover))",
          foreground: "hsl(var(--popover-foreground))",
        },
        card: {
          DEFAULT: "hsl(var(--card))",
          foreground: "hsl(var(--card-foreground))",
        },
        "chat-surface": "hsl(var(--chat-surface))",
      },
      backgroundImage: {
        "gradient-chat": "var(--gradient-chat)",
        "gradient-primary": "var(--gradient-primary)",
      },
      borderRadius: {
        lg: "var(--radius)",
        md: "calc(var(--radius) - 2px)",
        sm: "calc(var(--radius) - 4px)",
      },
      keyframes: {
        "accordion-down": {
          from: { height: "0" },
          to: { height: "var(--radix-accordion-content-height)" },
        },
        "accordion-up": {
          from: { height: "var(--radix-accordion-content-height)" },
          to: { height: "0" },
        },
      },
      animation: {
        "accordion-down": "accordion-down 0.2s ease-out",
        "accordion-up": "accordion-up 0.2s ease-out",
      },
    },
  },
  plugins: [require("tailwindcss-animate")],
} satisfies Config;

export default config;
```

## Usage Instructions

1. **Install Dependencies**: Make sure you have the required packages installed:
   - React, TypeScript, Tailwind CSS
   - Shadcn/ui components (Button, Textarea, etc.)
   - Lucide React icons
   - Date-fns for timestamp formatting

2. **API Integration**: Update the fetch URL in `Index.tsx` to point to your Python MCP server endpoint.

3. **Styling**: The interface uses a semantic color system that automatically supports dark/light mode.

4. **Customization**: Modify the gradient colors and chat styling in `index.css` to match your brand.

## Features

- Modern chat interface with message bubbles
- Real-time typing indicators
- Responsive design
- Dark/light mode support
- Smooth animations and transitions
- Error handling with toast notifications
- Auto-scroll to latest messages
- Enter to send, Shift+Enter for new line

Replace the API endpoint URL with your Python MCP server address and you're ready to go!