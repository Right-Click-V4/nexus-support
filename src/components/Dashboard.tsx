import TicketPulse from './TicketPulse';
import ChannelMix from './ChannelMix';
import Distribution from './Distribution';
import MyQueue from './MyQueue';
import TeamStatus from './TeamStatus';

/** Overview grid only — MetricBar lives in AgentShell so it is not doubled. */
export default function Dashboard() {
  return (
    <div className="space-y-5 p-4 md:p-5">
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
        <div className="xl:col-span-2 space-y-5">
          <TicketPulse />
          <MyQueue />
        </div>
        <div className="space-y-5">
          <ChannelMix />
          <Distribution />
          <TeamStatus />
        </div>
      </div>
    </div>
  );
}
