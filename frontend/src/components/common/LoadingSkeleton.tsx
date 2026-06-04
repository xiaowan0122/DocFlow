import { Skeleton, Card } from "antd";

interface LoadingSkeletonProps {
  rows?: number;
  cards?: number;
}

/**
 * Reusable loading skeleton for page content.
 */
export default function LoadingSkeleton({ rows = 3, cards = 1 }: LoadingSkeletonProps) {
  return (
    <>
      {Array.from({ length: cards }).map((_, i) => (
        <Card key={i} style={{ marginBottom: 16 }}>
          <Skeleton active paragraph={{ rows }} />
        </Card>
      ))}
    </>
  );
}
