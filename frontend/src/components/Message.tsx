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
    <div className={cn(
      "flex w-full mb-4 animate-in slide-in-from-bottom-2 duration-300",
      isUser ? "justify-end" : "justify-start"
    )}>
      <div className={cn(
        "max-w-[80%] rounded-2xl px-4 py-3 shadow-sm transition-all duration-200 hover:shadow-md",
        isUser 
          ? "bg-user-message text-user-message-foreground ml-12" 
          : "bg-assistant-message text-assistant-message-foreground mr-12"
      )}>
        <div className="whitespace-pre-wrap text-sm leading-relaxed">
          {content}
        </div>
        <div className={cn(
          "text-xs mt-2 opacity-60",
          isUser ? "text-right" : "text-left"
        )}>
          {timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
        </div>
      </div>
    </div>
  );
};